# BPMN Collaboration Patterns

This workflow demonstrates three different BPMN collaboration modeling approaches: vertical collaboration showing message flow between sending and receiving pools, conversation diagrams illustrating multi-participant interactions, and choreography patterns depicting sequential participant task exchanges from start to end.

```mermaid
flowchart TD
    A[Sending]
    B[Receiving]
    C[Participant 1]
    D[Participant 2]
    E[Participant 3]
    F{{Conversation 1}}
    G{{Conversation 2}}
    H((StartEvent))
    I[CT 1]
    J[CT 2]
    K[SC]
    L((EndEvent))
    
    A --> B
    C --> F
    D --> F
    C --> E
    D --> G
    G --> E
    H -->|a| I
    I -->|b| J
    J -->|c| K
    K -->|d| L
```
