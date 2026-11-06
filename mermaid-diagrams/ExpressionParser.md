# ExpressionParser

Each method has its own Mermaid block so renderers can display the diagrams
independently without needing to lay out one large graph.

## `add_token`

```mermaid
flowchart TD
    A([Start]) --> B["Classify the new token"]
    B --> C{"Cursor position supplied?"}
    C -->|Yes| D["Build the space-separated display"]
    D --> E{"Cursor outside display bounds?"}
    E -->|Yes| R([Return unchanged])
    E -->|No| F["Find the token at the cursor"]
    F --> G{"More existing tokens?"}
    G -->|No| G1{"Token list is nonempty?"}
    G1 -->|Yes| R
    G1 -->|No| W
    G -->|Yes| G2{"Cursor falls within current token?"}
    G2 -->|No| H["Advance past token and display separator"]
    H --> F
    G2 -->|Yes| I["Calculate offset within token"]
    I --> J{"Existing number and new numeric token or decimal?"}
    J -->|Yes| K{"Decimal already present?"}
    K -->|Yes| R
    K -->|No| L["Insert text into numeric token"]
    L --> M{"New token begins with decimal point?"}
    M -->|Yes| N["Prefix zero"]
    M -->|No| O["Store updated numeric token"]
    N --> O
    O --> R
    J -->|No| P{"Cursor is inside a numeric token?"}
    P -->|Yes| Q["Split number and insert new token between parts"]
    Q --> R
    P -->|No| S{"Cursor at token start?"}
    S -->|Yes| T["Insert before token"]
    S -->|No| U{"Cursor at token end?"}
    U -->|Yes| V["Insert after token"]
    U -->|No| R
    T --> R
    V --> R
    C -->|No| W{"Token list empty?"}
    W -->|Yes| X{"New token is decimal point?"}
    X -->|Yes| Y["Append zero-point token"]
    X -->|No| Z["Append new token"]
    Y --> AA([Return])
    Z --> AA
    W -->|No| AB["Inspect last token"]
    AB --> AC{"Can numeric token or decimal join last token?"}
    AC -->|Yes| AD["Append text to last token"]
    AC -->|No| AE{"Decimal already present?"}
    AE -->|Yes| R
    AE -->|No| AF{"New token is decimal point?"}
    AF -->|Yes| AG["Append zero-point token"]
    AF -->|No| AH["Append token separately"]
    AD --> AA
    AG --> AA
    AH --> AA
```

## `delete_token`

```mermaid
flowchart TD
    A([Start]) --> B{"Token list empty?"}
    B -->|Yes| R([Return])
    B -->|No| C["Build display string"]
    C --> D{"Cursor omitted?"}
    D -->|Yes| E["Use display end"]
    D -->|No| F["Use supplied cursor"]
    E --> G{"Cursor at or before start?"}
    F --> G
    G -->|Yes| R
    G -->|No| H["Clamp cursor to display bounds"]
    H --> I["Find character immediately before cursor"]
    I --> J{"Character belongs to a token or separator?"}
    J -->|No| R
    J -->|Yes| K["Map display position to token offset"]
    K --> L{"Token opens a function call?"}
    L -->|Yes| M["Find matching close and remove function group"]
    M --> R
    L -->|No| N{"Token is a multi-character number?"}
    N -->|Yes| O["Remove character at token offset"]
    O --> P{"Remaining token is nonempty and not a lone minus?"}
    P -->|Yes| Q["Store shortened number"]
    P -->|No| S["Remove numeric token"]
    N -->|No| T["Remove entire token"]
    Q --> R
    S --> R
    T --> R
```

## Token predicates and matching parentheses

```mermaid
flowchart TD
    A([Check token]) --> B{"Function token with opening parenthesis?"}
    B -->|Yes| C["Recognize as function opener"]
    B -->|No| D{"Plain opening parenthesis?"}
    D -->|Yes| C
    D -->|No| E{"Numeric literal or pi/e constant?"}
    E -->|Yes| F["Recognize as operand"]
    E -->|No| G["Not an operand or opener"]
    H([Find matching close]) --> I["Set nesting depth to zero"]
    I --> J["Inspect tokens from start index"]
    J --> K{"Opening token?"}
    K -->|Yes| L["Increase nesting depth"]
    K -->|No| M{"Closing parenthesis?"}
    M -->|Yes| N["Decrease nesting depth"]
    N --> O{"Depth is zero?"}
    O -->|Yes| P([Return matching index])
    O -->|No| Q["Continue scanning"]
    M -->|No| Q
    L --> Q
    Q --> R{"More tokens?"}
    R -->|Yes| J
    R -->|No| S([Return none])
```

## `_operand_spans`

```mermaid
flowchart TD
    A([Start]) --> B["Calculate each token's display offsets"]
    B --> C["Initialize operand span list"]
    C --> D{"More tokens?"}
    D -->|No| H["Initialize known spans"]
    D -->|Yes| E{"Token opens a group?"}
    E -->|Yes| F["Find matching close"]
    F --> G{"Matching close found?"}
    G -->|Yes| G1["Add span for complete group"]
    G -->|No| G2["Skip unmatched group"]
    E -->|No| I{"Token is numeric operand?"}
    I -->|Yes| I1["Add single-token operand span"]
    I -->|No| I2["Skip non-operand token"]
    G1 --> J["Inspect next token"]
    G2 --> J
    I1 --> J
    I2 --> J
    J --> D
    H --> K{"A new power span was added in last pass?"}
    K -->|No| Z([Return spans])
    K -->|Yes| L["Inspect known spans as possible power bases"]
    L --> M{"Span is immediately followed by ^?"}
    M -->|No| L
    M -->|Yes| N["Find exponent start and include optional sign"]
    N --> O{"Known span starts at exponent?"}
    O -->|No| L
    O -->|Yes| P["Combine base and exponent into a group span"]
    P --> Q{"Combined span is new?"}
    Q -->|Yes| R["Add span and mark another pass needed"]
    Q -->|No| L
    R --> L
    L --> K
```

## `_find_operand_span`

```mermaid
flowchart TD
    A([Start]) --> B{"Expression empty?"}
    B -->|Yes| R([Return none])
    B -->|No| C["Choose supplied cursor or display end"]
    C --> D["Clamp cursor to display bounds"]
    D --> E["Build operand spans"]
    E --> F{"A group contains cursor?"}
    F -->|Yes| G["Choose widest containing group"]
    G --> H([Return group])
    F -->|No| I{"An operand contains cursor?"}
    I -->|Yes| J["Choose narrowest containing operand"]
    J --> K([Return operand])
    I -->|No| L{"Cursor at end after an operator?"}
    L -->|Yes| R
    L -->|No| M["Find span with nearest boundary"]
    M --> N([Return nearest span or none])
```

## `toggle_sign`

```mermaid
flowchart TD
    A([Start]) --> B{"Expression empty?"}
    B -->|Yes| C["Set tokens to a lone minus"]
    C --> D([Return cursor after minus])
    B -->|No| E{"Expression is only a minus?"}
    E -->|Yes| F["Clear tokens"]
    F --> G([Return cursor at start])
    E -->|No| H["Find operand span at cursor"]
    H --> I{"Span found?"}
    I -->|No| R([Return none])
    I -->|Yes| J{"Span is one numeric token?"}
    J -->|Yes| K{"Separate unary minus precedes token?"}
    K -->|Yes| L["Remove separate minus"]
    L --> M([Return updated cursor])
    K -->|No| N{"Token begins with minus or plus?"}
    N -->|Minus| O["Remove leading minus"]
    N -->|Plus| P["Replace leading plus with minus"]
    N -->|Neither| Q["Prefix minus to numeric token"]
    O --> M
    P --> M
    Q --> M
    J -->|No| S{"Separate unary minus precedes group?"}
    S -->|Yes| T["Remove unary minus"]
    S -->|No| U["Insert minus before group"]
    T --> V([Return updated cursor])
    U --> V
```

## Power and reciprocal shortcuts

```mermaid
flowchart TD
    A([Apply power]) --> B["Find operand span"]
    B --> C{"Span found?"}
    C -->|No| D([Return false])
    C -->|Yes| E["Check for existing power or negative base"]
    E --> F{"Separate unary minus precedes base?"}
    F -->|Yes| G["Include sign and require grouping"]
    F -->|No| H["Keep operand bounds"]
    G --> I{"Grouping required?"}
    H --> I
    I -->|Yes| J["Replace base with parenthesized power"]
    I -->|No| K["Append power and exponent"]
    J --> L([Return true])
    K --> L
    M([Apply reciprocal]) --> N["Find operand span"]
    N --> O{"Span found?"}
    O -->|Yes| P["Include a preceding unary minus if present"]
    P --> Q["Replace operand with 1/(operand)"]
    Q --> R([Return])
    O -->|No| S{"Expression empty?"}
    S -->|Yes| T["Insert 1/("]
    S -->|No| U{"Last token is an operator?"}
    U -->|Yes| T
    U -->|No| V["Append *1/("]
    T --> R
    V --> R
```

## `insert_exponential` and result state

```mermaid
flowchart TD
    A([Insert exponential]) --> B["Clamp cursor or use display end"]
    B --> C["Find cursor location among tokens"]
    C --> D{"Cursor inside an operand?"}
    D -->|Yes| E["Split operand at cursor"]
    E --> F["Insert e and ^ between split parts"]
    F --> G([Return exponent cursor])
    D -->|No| H["Choose token insertion boundary"]
    H --> I{"More tokens to inspect?"}
    I -->|Yes| C
    I -->|No| J["Insert e and ^ at selected index"]
    J --> G
    K([Set result tokens]) --> L{"Result is integer-valued?"}
    L -->|Yes| M["Format without trailing .0"]
    L -->|No| N["Format as float text"]
    M --> O["Replace token list with formatted result"]
    N --> O
    O --> P([Return])
```

## Symbolic helper stubs

```mermaid
flowchart TD
    A([to_sympy_expr]) --> B["Implementation is not provided"]
    C([expr_to_numpy_func]) --> D["Implementation is not provided"]
    E([extract_coefficients]) --> F["Implementation is not provided"]
    G([format_string_function]) --> H["Implementation is not provided"]
```
