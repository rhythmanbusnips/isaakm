// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.observability;

import io.micrometer.tracing.Tracer;
import io.micrometer.tracing.otel.bridge.*;
import io.micrometer.tracing.propagation.Propagator;
import io.opentelemetry.api.trace.propagation.W3CTraceContextPropagator;
import io.opentelemetry.context.propagation.ContextPropagators;
import io.opentelemetry.context.Context;
import io.opentelemetry.sdk.trace.ReadWriteSpan;
import io.opentelemetry.sdk.trace.ReadableSpan;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.SpanProcessor;
import io.opentelemetry.sdk.trace.data.SpanData;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.support.DefaultListableBeanFactory;
import java.util.concurrent.*;
import static org.assertj.core.api.Assertions.*;

class TraceSupportTest {
    @Test void restoresRealW3cParentOnAnotherThreadAndClosesScopeAfterFailure() throws Exception {
        // The SDK can disable tracing when no processor is registered. Observe actual completed spans.
        var completed = new ConcurrentLinkedQueue<SpanData>();
        var recorder = new SpanProcessor() {
            @Override public boolean isStartRequired() { return false; }
            @Override public void onStart(Context context, ReadWriteSpan span) { }
            @Override public boolean isEndRequired() { return true; }
            @Override public void onEnd(ReadableSpan span) { completed.add(span.toSpanData()); }
        };
        try (var sdk = SdkTracerProvider.builder().addSpanProcessor(recorder).build();
             var executor = Executors.newSingleThreadExecutor()) {
            var otel=sdk.get("durable-outbox-test");
            Tracer tracer=new OtelTracer(otel,new OtelCurrentTraceContext(),event->{});
            Propagator propagator=new OtelPropagator(ContextPropagators.create(W3CTraceContextPropagator.getInstance()),otel);
            var beans=new DefaultListableBeanFactory();beans.registerSingleton("tracer",tracer);beans.registerSingleton("propagator",propagator);
            var support=new TraceSupport(beans.getBeanProvider(Tracer.class),beans.getBeanProvider(Propagator.class));
            assertThat(support.capture()).isNull();
            var request=tracer.nextSpan().name("request").start();String parent;
            try(var scope=tracer.withSpan(request)){parent=support.capture();}
            finally{request.end();}
            assertThat(parent).matches("00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}");
            String traceId=parent.split("-")[1];
            executor.submit(()->{
                assertThat(tracer.currentSpan()).isNull();
                assertThatThrownBy(()->support.publish(parent,()->{
                    assertThat(tracer.currentSpan().context().traceId()).isEqualTo(traceId);
                    assertThat(tracer.currentSpan().context().spanId()).isNotEqualTo(parent.split("-")[2]);
                    throw new IllegalStateException("simulated transport failure");
                })).isInstanceOf(IllegalStateException.class);
                assertThat(tracer.currentSpan()).isNull();return null;
            }).get(5,TimeUnit.SECONDS);
            support.publish("untrusted arbitrary text",()->assertThat(tracer.currentSpan()).isNull());
            assertThat(completed).extracting(SpanData::getName).containsExactly("request", "outbox.publish");
            var child = completed.stream().skip(1).findFirst().orElseThrow();
            assertThat(child.getParentSpanId()).isEqualTo(parent.split("-")[2]);
            assertThat(child.getTraceId()).isEqualTo(traceId);
        }
    }
}
