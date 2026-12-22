// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.common.exception;

public class ResourceNotFoundException extends RuntimeException {

    public ResourceNotFoundException(String resource, Object id) {
        super(resource + " with id " + id + " not found");
    }
}
