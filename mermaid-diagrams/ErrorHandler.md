# ErrorHandler

Each method is shown in its own Mermaid block to keep the diagrams small and
compatible with Markdown preview extensions.

## `validate_syntax`

```mermaid
flowchart TD
    A([Start]) --> B{"Token list empty?"}
    B -->|Yes| R([Return false])
    B -->|No| C["Collect supported function names"]
    C --> D["Initialize normalized tokens and index"]
    D --> E{"More input tokens?"}
    E -->|No| F["Initialize operators, depth, and operand state"]
    E -->|Yes| G["Read current token"]
    G --> H{"Token is a string?"}
    H -->|No| R
    H -->|Yes| I{"Token is a function name?"}
    I -->|Yes| J{"Next token is opening parenthesis?"}
    J -->|No| R
    J -->|Yes| K["Append function-opening token and skip parenthesis"]
    I -->|No| L["Append ordinary token"]
    K --> E
    L --> E
    F --> M{"More normalized tokens?"}
    M -->|No| N{"All groups closed and final operand complete?"}
    M -->|Yes| O["Read next token"]
    O --> P{"Function opener or plain opening parenthesis?"}
    P -->|Yes| Q["Increase depth and expect operand"]
    P -->|No| S{"Closing parenthesis?"}
    S -->|Yes| T{"No matching opener or operand still expected?"}
    T -->|Yes| R
    T -->|No| U["Decrease depth and mark operand complete"]
    S -->|No| V{"Arithmetic operator?"}
    V -->|Yes| W{"Unary plus or minus while expecting operand?"}
    W -->|Yes| X["Keep expecting operand"]
    W -->|No| Y{"Operand already expected?"}
    Y -->|Yes| R
    Y -->|No| Z["Expect operand after binary operator"]
    V -->|No| AA{"Token is a valid operand?"}
    AA -->|No| R
    AA -->|Yes| AB["Mark operand complete"]
    Q --> M
    U --> M
    X --> M
    Z --> M
    AB --> M
    N -->|Yes| AC([Return true])
    N -->|No| R
```

## `_is_operand`

```mermaid
flowchart TD
    A([Start]) --> B{"Token is pi or e?"}
    B -->|Yes| C([Return true])
    B -->|No| D{"Token converts to float?"}
    D -->|Yes| C
    D -->|No| E["Match signed numeric or pi/e sequence"]
    E --> F([Return pattern-match result])
```

## `translate_exception`

```mermaid
flowchart TD
    A([Start]) --> B{"ZeroDivisionError?"}
    B -->|Yes| C["Map to DIV_ZERO"]
    B -->|No| D{"SyntaxError?"}
    D -->|Yes| E["Map to SYNTAX_ERROR"]
    D -->|No| F{"TypeError?"}
    F -->|Yes| G["Map to NON_NUMERIC_INPUT"]
    F -->|No| H{"ValueError?"}
    H -->|No| I{"ArithmeticError?"}
    H -->|Yes| J["Lowercase exception detail"]
    J --> K{"Detail mentions empty expression?"}
    K -->|Yes| L["Map to EMPTY_INPUT"]
    K -->|No| M{"Detail mentions invalid number?"}
    M -->|Yes| G
    M -->|No| N{"Detail mentions syntax failure?"}
    N -->|Yes| E
    N -->|No| O{"Detail mentions domain or undefined operation?"}
    O -->|Yes| P["Map to DOMAIN_ERROR"]
    O -->|No| Q["Map to INVALID_INPUT"]
    I -->|Yes| P
    I -->|No| Q
    C --> R["Append user-facing message to history"]
    E --> R
    G --> R
    L --> R
    P --> R
    Q --> R
    R --> S([Return error type and message])
```

## Error history

```mermaid
flowchart TD
    A([get_history]) --> B["Join recorded messages with newline"]
    B --> C([Return formatted history])
    D([delete_history]) --> E["Clear history list in place"]
    E --> F([Return])
```
