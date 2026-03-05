# Password Reset Process

This workflow handles secure password reset requests by validating user identity through multiple verification steps including CAPTCHA, email confirmation, token validation, and optional two-factor authentication before allowing password changes. The process includes security measures like token expiration checks and event logging while providing consistent user feedback regardless of account existence.

```mermaid
flowchart TD
    A((Begin))
    B[User enters username in reset form]
    C[User solves a CATPCHA or similar check]
    D[Advise user an email has been sent whether an account exists or not]
    E{Account exists for username?}
    F[Delete any existing reset tokens for user]
    G[Send email with password reset URL]
    H[User Navigates to Reset URL]
    I{Reset Token Valid?}
    J{Reset Token Unexpired?}
    K[Advise user to restart the process]
    L[Further Identity verification Secret question 2 factor Auth]
    M[Allow Password to be changed]
    N[Delete reset token from storage]
    O[Email User confirmation of change]
    P[Log event]
    Q((END))
    
    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Yes| F
    F --> G
    G --> H
    H --> I
    I -->|Yes| J
    J -->|Yes| L
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q
    E -->|No| K
    I -->|No| K
    J -->|No| K
    K --> P
```
