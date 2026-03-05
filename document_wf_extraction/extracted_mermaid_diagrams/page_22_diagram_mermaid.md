# G2N Monthly Reconciliation Process

This workflow manages the monthly reconciliation of 1A Summary files from DJMS-AC with G2N workbooks, involving file creation, data matching, discrepancy resolution, and multi-level approval between Production Control, Disbursing Operations, and Personnel Office. The process ensures accurate financial reconciliation through systematic verification, correction procedures, and formal sign-off before retention.

```mermaid
flowchart TD
    A([Start])
    B["1. Monthly, DJMS-AC Production Control creates the 1A Summary file"]
    C["2. Disbursing Accountant downloads 1A file from DJMS, imports to Excel format, & emails to PERS OFF monthly"]
    D["3. Disbursing Accountant summarizes and crosswalks 1A file SAFIDs, creating 'G2N_MONTH_YR' workbook"]
    E["4. Disbursing Accountant matches 'out of balance' amounts in G2N workbook to last amount in 1A file"]
    F{"Do Amounts Match?"}
    G["5a. Disbursing Accountant reviews JUH099C0119 report"]
    H["5b. Disbursing Accountant downloads correct 1A file"]
    I{"Correct 1A file imported?"}
    J["5c. Contact DJMS-AC Production Control for resolution"]
    K["6a. DJMS-AC Production Control researches and resolves discrepancy"]
    L{"Regenerate the 1A file?"}
    M["6b. Disbursing Accountant corrects G2N workbook created from original 1A file"]
    N["7. Using JUH099871 report, Disbursing Accountant verifies suppressed and carried-forward amounts and makes corrections."]
    O["8. Disbursing Accountant prints G2N workbook and provides to Deputy Director, Disbursing"]
    P["9. Deputy Director, Disbursing, reviews and approves G2N Reconciliation printout and sends scanned copy to PERS OFF."]
    Q["10. PERS OFF reviews and signs G2N Reconciliation and returns to Disbursing Operations for retention."]
    R((1))
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F -->|No| G
    F -->|Yes| N
    G --> H
    H --> I
    I -->|No| H
    I -->|Yes| J
    J --> K
    K --> L
    L -->|Yes| B
    L -->|No| M
    M --> O
    N --> O
    O --> P
    P --> Q
    Q --> R
```
