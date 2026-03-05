# BPMN Sub-Process Examples

This workflow demonstrates various BPMN sub-process modeling techniques including expanded sub-processes, collapsed sub-processes, and multi-lane organizational structures. It serves as a reference guide for different ways to represent hierarchical process decomposition and swimlane configurations.

```mermaid
flowchart TD
    A((StartEvent))
    B((SubProcessStart))
    C[Activity]
    D((SubProcessEnd))
    E((EndEvent))
    F((StartEvent))
    G[SubProcess]
    H((EndEvent))
    I((SubProcessStart))
    J[Activity]
    K((SubProcessEnd))
    L[Manual Task]
    M[Sub Process]
    N[Document]
    O[User Task]
    
    A -->|a| B
    B -->|b| C
    C -->|c| D
    D -->|d| E
    F -->|a| G
    G -->|d| H
    I -->|b| J
    J -->|c| K
    L -->|a| M
    M -->|b| O
    N -->|c| O
```
