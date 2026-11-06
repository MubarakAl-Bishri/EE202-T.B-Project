# MathEngine

The flowcharts are split into small, independent Mermaid blocks. This avoids
large nested subgraphs and lets Markdown preview extensions render each method
separately.

## `evaluate`

```mermaid
flowchart TD
    A([Start]) --> B{"Token list empty?"}
    B -->|Yes| C([Raise ValueError])
    B -->|No| D["Copy tokens"]
    D --> E["Normalize function tokens and split constants"]
    E --> F["Insert implicit multiplication"]
    F --> G{"Parentheses remain?"}
    G -->|No| N["Replace top-level constants"]
    G -->|Yes| H{"Closing parenthesis exists?"}
    H -->|No| I([Raise mismatched-parentheses error])
    H -->|Yes| J["Find first close and matching open"]
    J --> K{"Matching open found?"}
    K -->|No| L([Raise unexpected-close error])
    K -->|Yes| M["Extract inner tokens"]
    M --> M1{"Inner expression empty?"}
    M1 -->|Yes| M2([Raise empty-parentheses error])
    M1 -->|No| M3["Convert inner constants"]
    M3 --> M4["Evaluate inner expression with apply_pemdas"]
    M4 --> O{"Opening parenthesis belongs to a function?"}
    O -->|No| P["Replace group with inner result"]
    P --> G
    O -->|Yes| Q["Dispatch to trig, logarithm/exponential, or power/root"]
    Q --> R["Replace complete function call with result"]
    R --> G
    N --> S["Evaluate remaining tokens with apply_pemdas"]
    S --> T{"Result magnitude is within epsilon?"}
    T -->|Yes| U["Normalize result to zero"]
    T -->|No| V["Keep calculated result"]
    U --> W["Save current_result"]
    V --> W
    W --> X([Return result])
```

## `_split_constant_token` and `_insert_implicit_multiplication`

```mermaid
flowchart TD
    A([Split token]) --> B{"Token is exactly pi or e?"}
    B -->|Yes| C([Return token])
    B -->|No| D{"Token converts to float?"}
    D -->|Yes| C
    D -->|No| E["Separate optional leading sign"]
    E --> F["Find numeric and pi/e fragments"]
    F --> G{"Fragments cover entire remaining token?"}
    G -->|No| H([Return original token])
    G -->|Yes| I([Return sign and fragments])
    J([Insert implicit multiplication]) --> K["Initialize output"]
    K --> L{"More tokens?"}
    L -->|No| M([Return output])
    L -->|Yes| N["Read next token"]
    N --> O{"Previous output ends operand and token starts operand?"}
    O -->|Yes| P["Append multiplication operator"]
    O -->|No| Q["Keep tokens adjacent"]
    P --> R["Append current token"]
    Q --> R
    R --> L
```

## `apply_pemdas`

```mermaid
flowchart TD
    A([Start]) --> B{"Token list empty?"}
    B -->|Yes| C([Raise ValueError])
    B -->|No| D["Copy tokens and initialize parser position"]
    D --> E["Set operator precedence"]
    E --> F["Parse expression at minimum precedence zero"]
    F --> G{"All tokens consumed?"}
    G -->|No| H([Raise unexpected-token error])
    G -->|Yes| I([Return result as float])
    J([Parse expression]) --> K{"Input tokens remain?"}
    K -->|No| L([Raise unexpected-end error])
    K -->|Yes| M["Read next token"]
    M --> N{"Token is unary plus or minus?"}
    N -->|Yes| O["Recursively parse operand at unary precedence"]
    O --> P{"Unary sign is minus?"}
    P -->|Yes| Q["Negate operand"]
    P -->|No| R["Keep operand"]
    N -->|No| S["Convert numeric token or resolve pi/e"]
    S --> T{"Token is a valid number or constant?"}
    T -->|No| U([Raise invalid-number error])
    T -->|Yes| V["Set accumulated left value"]
    Q --> W["Inspect following binary operator"]
    R --> W
    V --> W
    W --> X{"More tokens remain?"}
    X -->|No| Y([Return left value])
    X -->|Yes| Z{"Operator is supported?"}
    Z -->|No| AA([Raise unexpected-token error])
    Z -->|Yes| AB{"Precedence below current minimum?"}
    AB -->|Yes| Y
    AB -->|No| AC["Advance position and choose recursive precedence"]
    AC --> AD["Recursively parse right operand"]
    AD --> AE{"Operator is exponent?"}
    AE -->|Yes| AF["Raise left value to right value"]
    AE -->|No| AG["Apply arithmetic operation"]
    AF --> W
    AG --> W
```

## `set_angle_mode` and `execute_trig`

```mermaid
flowchart TD
    A([Set angle mode]) --> B["Store requested mode"]
    B --> C([Return])
    D([Evaluate trig function]) --> E{"Function is sin, cos, or tan?"}
    E -->|Yes| F{"Mode is degrees?"}
    F -->|Yes| G["Convert input to radians"]
    F -->|No| H["Use input radians"]
    G --> I{"Function is sin?"}
    H --> I
    I -->|Yes| J["Compute sine"]
    I -->|No| K{"Function is cos?"}
    K -->|Yes| L["Compute cosine"]
    K -->|No| M{"Cosine magnitude near zero?"}
    M -->|Yes| N([Raise tangent-undefined error])
    M -->|No| O["Compute tangent"]
    J --> P{"Result magnitude within epsilon?"}
    L --> P
    O --> P
    P -->|Yes| Q([Return zero])
    P -->|No| R([Return result])
    E -->|No| S{"Function is inverse trig?"}
    S -->|No| T([Raise invalid-operation error])
    S -->|Yes| U{"asin or acos input outside [-1, 1]?"}
    U -->|Yes| V([Raise invalid-input error])
    U -->|No| W["Compute inverse trig result"]
    W --> X{"Mode is degrees?"}
    X -->|Yes| Y["Convert result to degrees"]
    X -->|No| Z["Keep result in radians"]
    Y --> AA([Return result])
    Z --> AA
```

## `execute_arithmetic`

```mermaid
flowchart TD
    A([Start]) --> B{"Operator is plus?"}
    B -->|Yes| C([Return a + b])
    B -->|No| D{"Operator is minus?"}
    D -->|Yes| E([Return a - b])
    D -->|No| F{"Operator is multiplication?"}
    F -->|Yes| G([Return a * b])
    F -->|No| H{"Operator is division?"}
    H -->|No| I([Raise unsupported-operator error])
    H -->|Yes| J{"Divisor is zero?"}
    J -->|Yes| K([Raise ZeroDivisionError])
    J -->|No| L([Return a / b])
```

## `execute_log_exp`

```mermaid
flowchart TD
    A([Start]) --> B{"Function is ln or log and input is not positive?"}
    B -->|Yes| C([Raise domain error])
    B -->|No| D{"Function is ln?"}
    D -->|Yes| E([Return natural logarithm])
    D -->|No| F{"Function is log?"}
    F -->|Yes| G([Return base-10 logarithm])
    F -->|No| H{"Function is exponential?"}
    H -->|Yes| I([Return e raised to input])
    H -->|No| J([Raise invalid-operation error])
```

## `execute_power_root`

```mermaid
flowchart TD
    A([Start]) --> B{"Function is square?"}
    B -->|Yes| C([Return input squared])
    B -->|No| D{"Function is cube?"}
    D -->|Yes| E([Return input cubed])
    D -->|No| F{"Function is reciprocal?"}
    F -->|Yes| G{"Input is zero?"}
    G -->|Yes| H([Raise ZeroDivisionError])
    G -->|No| I([Return reciprocal])
    F -->|No| J{"Function is square-root variant?"}
    J -->|No| K([Raise invalid-operation error])
    J -->|Yes| L{"Input is negative?"}
    L -->|Yes| M([Raise square-root domain error])
    L -->|No| N([Return square root])
```
