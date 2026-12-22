// free signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.user;

import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface UserIdentityRepository extends JpaRepository<UserIdentity, Long> {
    @EntityGraph(attributePaths = "user")
    Optional<UserIdentity> findByIssuerAndSubject(String issuer, String subject);
}
