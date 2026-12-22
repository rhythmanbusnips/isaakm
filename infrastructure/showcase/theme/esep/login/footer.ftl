<#macro content>
  <#-- The same short-lived Keycloak session identifies the recipient on the local SMTP side. -->
  <#if authenticationSession?? && (pageId == "login-verify-email" || pageId == "verify-email")>
    <span hidden id="esep-inbox" data-session="${authenticationSession.authSessionIdHash}" data-tab="${authenticationSession.tabId}"></span>
  </#if>
</#macro>
