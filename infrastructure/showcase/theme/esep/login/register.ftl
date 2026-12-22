<#import "template.ftl" as layout>
<#import "field.ftl" as field>
<#import "user-profile-commons.ftl" as fields>
<#import "register-commons.ftl" as registration>
<#import "password-validation.ftl" as validator>

<@layout.registrationLayout displayMessage=messagesPerField.exists('global') displayRequiredFields=true; section>
  <#if section == "header">
    ${msg(messageHeader!"registerTitle")}
  <#elseif section == "form">
    <form id="kc-register-form" method="post" action="${url.registrationAction}" class="${properties.kcFormClass!}">
      <@fields.userProfileFormFields; callback, attribute>
      </@fields.userProfileFormFields>
      <#-- Keycloak 26.8 asks for a password after email verification in this realm. -->
      <#if passwordRequired??>
        <@field.password name="password" required=true label=msg("password") autocomplete="new-password" />
        <@field.password name="password-confirm" required=true label=msg("passwordConfirm") autocomplete="new-password" />
        <@validator.templates/>
        <@validator.script field="password"/>
      </#if>
      <@registration.termsAcceptance/>
      <div id="kc-form-buttons">
        <button type="submit" disabled>${msg("doRegister")}</button>
        <noscript>${msg("demoEnableJs")}</noscript>
      </div>
      <div id="kc-form-options"><a href="${url.loginUrl}">${msg("backToLogin")}</a></div>
    </form>
  </#if>
</@layout.registrationLayout>
