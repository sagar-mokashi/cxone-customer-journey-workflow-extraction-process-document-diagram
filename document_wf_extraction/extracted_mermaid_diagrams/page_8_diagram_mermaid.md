# Nuclear Plant Operations Management

This workflow manages the core processes of a nuclear power plant to produce electricity, coordinating work management, plant operations, engineering, materials, fuel management, and support services. The process hierarchy breaks down from 9 main processes into 46 subprocesses, activities, and tasks to ensure safe and efficient electricity production.

```mermaid
flowchart TD
    A["EUCG Code | 9 Processes"]
    B["EUCG Code | 46 Subprocesses"]
    C["Activity level"]
    D["Task"]
    E["Electricity Production"]
    F["Operate Plant"]
    G["Design Engineering / Configuration Management"]
    H["Work Management"]
    I["Plant Engineering / Equipment Reliability"]
    J["Materials & Services"]
    K["Support Services"]
    L["Loss Prevention"]
    M["Training"]
    N["Nuclear Fuel"]
    
    A --> B
    B --> C
    C --> D
    D --> C
    F --> E
    G --> H
    H --> I
    H --> F
    H --> J
    J --> H
    K --> G
    K --> J
    N --> I
    N --> J
```
