# G2N Reconciliation Process

This workflow manages the reconciliation of payment files and reports by comparing amounts and deductions, creating vouchers in the disbursing system, and obtaining approval for payment processing. The process includes validation checkpoints, error correction loops, and multi-level review before final approval by the Disbursing Deputy Director.

```mermaid
flowchart TD
    A(("1"))
    B["11a. Disbursing Accountant retrieves 6 payment files and compares to JUH099C160 report and G2N_MONTH_YR workbook."]
    C{"Do amounts and gross deductions match?"}
    D["12. Disbursing Accountant populates 6 separate tabs in DJMS_WKS_MMYY workbook using 6 payment files and the JUH099C160 and JUH099C194X reports."]
    E["11b. Disbursing Accountant locates and corrects data entry or formula errors."]
    F["13. Disbursing Technician manually creates vouchers in the disbursing system, signs voucher cover sheet, and returns it to Disbursing Accountant"]
    G["14. Disbursing Accountant reviews LOA and voucher amount for accuracy."]
    H{"Are LOA and amounts correct?"}
    I["15. Disbursing Accountant looks for and corrects data or formula errors in the DJMS_WKS_MMYY spreadsheet. Otherwise, the Disbursing Technician corrects the voucher in the disbursing system."]
    J["16. Disbursing Deputy Director reviews reconciliation for accuracy and approves payment vouchers for processing."]
    K["G2N Recon process ends"]
    L["OPD Process"]
    
    A --> B
    B --> C
    C -->|Yes| D
    C -->|No| E
    E --> C
    D --> F
    F --> G
    G --> H
    H -->|No| I
    I --> G
    H -->|Yes| J
    J --> K
    K --> L
```
