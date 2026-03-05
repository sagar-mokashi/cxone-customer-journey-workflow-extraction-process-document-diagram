# Equipment Purchase and Acquisition

This workflow manages the complete process of purchasing equipment, from initial request and approval through contract award, delivery, and asset recording. It involves multiple departments including program office, financial management, contracting, logistics, and receiving locations to ensure proper authorization, funding verification, procurement, and property management.

```mermaid
flowchart TD
    A(("Start"))
    B["1. Complete Equipment Purchase Request"]
    C["2. Route to authorizing official for approval"]
    D{"EPR Approved?"}
    E["3. Return to requestor for reconsideration"]
    F(("To A"))
    G(("A"))
    H["4. Certifying official verifies availability of funds"]
    I{"Funds certified?"}
    J["5. Process EPR"]
    K["6. Award contract and send obligation to budget system"]
    L["7a. Verify obligation and approve for posting"]
    M["7b. Property Specialist notified of awarded contract"]
    N["8. Property Specialist notifies receiving location of impending delivery"]
    O["9. Receiving location accepts delivery of equipment"]
    P["10. Property Custodian barcodes property and enters into property system"]
    Q["11. Property Specialist prepares Asset Valuation form, updates DPROP, uploads DD-250 to WAWF and forwards asset package to Financial Mgmt"]
    R(("To B"))
    S["12. Financial Mgmt Accountant reviews and verifies asset acquisition cost"]
    T(("B"))
    U["Continue to Property Mgmt"]
    
    A --> B
    B --> C
    C --> D
    D -->|No| E
    E --> B
    D -->|Yes| F
    G --> H
    H --> I
    I -->|Yes| J
    I -->|No| B
    J --> K
    K --> L
    K --> M
    M --> N
    N --> O
    O --> P
    P --> Q
    Q --> R
    L --> S
    S --> T
    P --> U
```
