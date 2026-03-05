# Customer Product Approval

A sequential approval workflow that first validates the customer and then approves the associated product. Both approval steps must be completed in order before the process concludes.

```mermaid
flowchart TD
    A((Start))
    B[Approve Customer]
    C[Approve Product]
    D((End))
    
    A --> B
    B --> C
    C --> D
```
