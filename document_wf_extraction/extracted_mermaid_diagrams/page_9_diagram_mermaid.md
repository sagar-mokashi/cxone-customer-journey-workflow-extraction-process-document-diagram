# PBHCI Patient Screening

This workflow manages the process of screening patients for PBHCI (Primary and Behavioral Health Care Integration) eligibility, from initial patient interest through contact attempts, appointment scheduling, screening completion, and transfer to care management for eligible patients.

```mermaid
flowchart TD
    A{"Patient interested?"}
    B["Document for follow up"]
    C["Refer to PBHCI for screening"]
    D["Contact patient"]
    E{"Able to contact?"}
    F(("See "Can't Contact" workflow"))
    G{"Shows for Appt.?"}
    H(("See "No-Show" Workflow"))
    I["Conduct screening"]
    J{"Elig.?"}
    K(("See "Not Eligible" Workflow"))
    L(("See "Eligible" Workflow"))
    M["Conduct Warm Transfer to Nurse Care Manager"]
    
    A -->|N| B
    A -->|Y| C
    C --> D
    D --> E
    E -->|Y| G
    E -->|N| F
    G -->|N| H
    G --> I
    I --> J
    J -->|N| K
    J -->|Y| L
    L --> M
```
