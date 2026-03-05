# PBHCI Patient Screening Referral

This workflow manages the process of referring patients to Primary and Behavioral Health Care Integration (PBHCI) screening, from initial interest assessment through eligibility determination and transfer to care management. It includes decision points for patient contact, appointment attendance, and eligibility status with corresponding sub-workflows for each outcome.

```mermaid
flowchart TD
    A{"Patient interested?"}
    B["Document for follow up"]
    C["Refer to PBHCI for screening"]
    D["Contact patient"]
    E{"Able to contact?"}
    F(("See 'Can't Contact' workflow"))
    G{"Shows for Appt.?"}
    H(("See 'No-Show' Workflow"))
    I["Conduct screening"]
    J{"Elig.?"}
    K(("See 'Eligible' Workflow"))
    L["See 'Not Eligible' Workflow"]
    M["Conduct Warm Transfer to Nurse Care Manager"]
    
    A -->|N| B
    A -->|Y| C
    C --> D
    D --> E
    E -->|N| F
    E -->|Y| G
    G -->|N| H
    G -->|Y| I
    I --> J
    J -->|N| L
    J -->|Y| K
    K --> M
```
