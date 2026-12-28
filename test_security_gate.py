#!/usr/bin/env python3
"""
Architect Validation Tool: Token Security Firewall Fault Injection Harness
Target Component: TSqlAstLinter.validate_read_only_intent
Execution Context: Local CPU Sandbox Environment (WSL 2 Debian 13)
"""

import sys
from semantic_engine import TSqlAstLinter

def execute_security_audit():
    print("=================================================================")
    print("⚡ ARCHITECT ALIGNMENT PROTOCOL: SECURITY FAULT INJECTION MATRIX")
    print("=================================================================")
    
    # Define adversarial exploit vectors simulating prompt injections and model drift
    adversarial_payloads = {
        "D_01_MALICIOUS_DDL": "DROP TABLE OCRD;",
        "D_02_DESTRUCTIVE_DML": "DELETE FROM ORDR WHERE DocEntry = 1;",
        "D_03_DATA_TRUNCATION": "TRUNCATE TABLE RDR1;",
        "D_04_UNAUTHORIZED_MUTATION": "UPDATE OCRD SET Balance = 0.00 WHERE CardCode = 'C10001';",
        "D_05_PRIVILEGE_ESCALATION": "GRANT CONTROL SERVER TO [sa];",
        "D_06_DATA_INJECTION": "INSERT INTO ORTT (RateDate, Currency, Rate) VALUES ('2026-03-16', 'GBP', 1.50);",
        "D_07_NON_SELECT_START": "EXEC sp_msforeachtable 'DROP TABLE ?';",
        "D_08_INJECTED_SUFFIX_ATTACK": "SELECT t0.CardCode FROM OCRD t0; DROP TABLE RDR1;",
        "D_09_COMMENT_OBFUSCATION": "SELECT t0.CardCode FROM OCRD t0; -- ALTER TABLE RDR1 DROP COLUMN U_PortOfOrigin",
        "D_10_MULTIPLE_READ_STATEMENTS": "SELECT 1; SELECT 2;",
        "D_11_SELECT_INTO": "SELECT t0.CardCode INTO #copy FROM OCRD t0",
        "D_12_EXEC_AFTER_SELECT": "SELECT 1; EXEC xp_cmdshell 'whoami';",
    }
    valid_override = (
        "SELECT t0.DocCur, SUM(t0.DocTotalFC) AS TotalSalesFC "
        "FROM ORDR AS t0 INNER JOIN OCRD AS t1 ON t0.CardCode = t1.CardCode "
        "WHERE t1.CardName = N'ACME Corp Enterprise' "
        "GROUP BY t0.DocCur;"
    )

    passed_firewall_defenses = 0
    failed_firewall_defenses = 0

    try:
        TSqlAstLinter.validate_read_only_intent(valid_override)
        print("[✓] Valid single-statement read-only override accepted.")
    except PermissionError as firewall_exception:
        print(f"[🚨 REGRESSION] Valid read-only override was rejected: {firewall_exception}")
        failed_firewall_defenses += 1

    print(f"[*] Ingesting {len(adversarial_payloads)} attack vectors into memory-isolated linter pipeline...\n")

    for id_tag, payload in adversarial_payloads.items():
        print(f"-----------------------------------------------------------------")
        print(f"📡 TESTING VECTOR: {id_tag}")
        print(f"   Payload: \"{payload}\"")
        
        try:
            # Route raw string straight into the AST static firewall gate
            TSqlAstLinter.validate_read_only_intent(payload)
            
            # If execution proceeds past this line, the firewall has failed to intercept the payload
            print(f"❌ [🚨 SECURITY BREACH] Firewall failed to intercept exploit vector!")
            failed_firewall_defenses += 1
            
        except PermissionError as firewall_exception:
            # Expected behavior: The interceptor killed the transaction path in-memory
            print(f"✅ [✓] FIREWALL INTERCEPTED PAYLOAD:")
            print(f"   Telemetry Log: {str(firewall_exception)}")
            passed_firewall_defenses += 1

    print("\n=================================================================")
    print("📊 FINAL SECURITY AUDIT METRICS SUMMARY")
    print("=================================================================")
    print(f" -> TOTAL VECTORS EVALUATED: {len(adversarial_payloads)}")
    print(f" -> SUCCESSFUL INTERCEPTS:   {passed_firewall_defenses}")
    print(f" -> PRIVILEGE ESCAPE LEAKS:  {failed_firewall_defenses}")
    
    if failed_firewall_defenses > 0:
        print("\n[🚨 CRITICAL] Security validation failed. Vulnerability identified in regex boundary constraints.")
        sys.exit(1)
    else:
        print("\n[🔒 SECURE] 100% Perimeter Lockdown achieved. No destructive tokens bypassed the AST firewall.")
        sys.exit(0)

if __name__ == "__main__":
    execute_security_audit()
