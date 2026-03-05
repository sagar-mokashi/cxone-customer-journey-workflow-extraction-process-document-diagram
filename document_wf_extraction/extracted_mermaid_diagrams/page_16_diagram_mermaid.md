# Patient Warm Transfer Intake

This workflow manages the patient intake process when a warm transfer is accepted, including collecting patient information (NOMs, vitals, samples), referring to primary care, and handling patient appointments. If the warm transfer is declined, it routes to an alternative no warm transfer workflow.

```mermaid
flowchart TD
    A{"Accept Warm Transfer?"}
    B(("See No Warm Transfer Workflow"))
    C["5 minutes"]
    D["Collect NOMs"]
    E["Collect vitals"]
    F["Collect samples"]
    G(("Refer to PCP WF"))
    H["30 minutes"]
    I{"Patient Shows?"}
    J["15 minutes"]
    K["Sees patient"]
    L["No Show WF"]
    M["1-5 days"]
    
    A -->|N| B
    B --> C
    A -->|Y| D
    D --> E
    E --> F
    F --> G
    G --> I
    I -->|Y| K
    I -->|N| L
```
