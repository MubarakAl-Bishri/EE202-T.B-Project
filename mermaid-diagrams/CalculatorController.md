# CalculatorController

Each flowchart is independent to keep the diagrams readable in Markdown
previews and compatible with renderers that struggle with large graphs.

## Setup and input

```mermaid
flowchart TD
    A([Create controller]) --> B["Store UI and create parser, engine, and error handler"]
    B --> C([Call init_ui])
    C --> D{"Radians button selected?"}
    D -->|Yes| E["Set engine to radians"]
    D -->|No| F["Set engine to degrees"]
    E --> G["Configure expression and result widgets"]
    F --> G
    G --> H["Render empty expression and initial result"]
    I([Token button clicked]) --> J{"Token empty?"}
    J -->|Yes| R([Ignore input])
    J -->|No| K["Read current expression and translate cursor"]
    K --> L{"Exponential shortcut?"}
    L -->|Yes| M{"Length limit allows shortcut?"}
    M -->|No| X["Show length error"]
    M -->|Yes| N["Insert e^ template and move cursor to exponent"]
    N --> Y["Reset result and sync display"]
    L -->|No| O{"Square or cube shortcut?"}
    O -->|Yes| P{"Length limit allows shortcut?"}
    P -->|No| X
    P -->|Yes| Q["Apply power to operand at cursor"]
    Q --> Y
    O -->|No| S{"Reciprocal shortcut?"}
    S -->|Yes| T{"Length limit allows shortcut?"}
    T -->|No| X
    T -->|Yes| U["Apply reciprocal and sync display"]
    U --> Y
    S -->|No| V{"Leading binary operator?"}
    V -->|Yes| R
    V -->|No| W{"Normal insertion exceeds length limit?"}
    W -->|Yes| X
    W -->|No| Z["Insert token through parser"]
    Z --> AA["Reset result and compare old/new expressions"]
    AA --> AB{"Expression changed?"}
    AB -->|No| AC["Preserve cursor"]
    AB -->|Yes| AD{"Cursor was at expression end?"}
    AD -->|Yes| AE["Place cursor at new end"]
    AD -->|No| AF["Find cursor after inserted token"]
    AC --> Y
    AE --> Y
    AF --> Y
    X --> R
```

## Editing, angle mode, and calculation

```mermaid
flowchart TD
    A([Delete clicked]) --> B["Save display cursor and parser cursor"]
    B --> C["Delete parser token before cursor"]
    C --> D["Render updated expression"]
    D --> E{"Cursor was supplied?"}
    E -->|Yes| F["Map cursor across changed display region"]
    E -->|No| G["Use default end position"]
    F --> H["Reset result"]
    G --> H
    I([Clear clicked]) --> J["Clear parser tokens"]
    J --> K["Render empty expression and move cursor to start"]
    K --> L["Reset result"]
    M([Angle selector toggled]) --> N["Set engine angle mode"]
    O([Sign toggle clicked]) --> P["Translate cursor to parser position"]
    P --> Q["Toggle operand sign in parser"]
    Q --> S{"Parser returned updated cursor?"}
    S -->|Yes| T["Use updated cursor"]
    S -->|No| U["Preserve original cursor"]
    T --> V["Reset result and sync display"]
    U --> V
    W([Calculate clicked]) --> X["Copy parser tokens"]
    X --> Y{"Syntax is valid?"}
    Y -->|No| Z["Translate syntax or empty-input error"]
    Z --> AA["Show error"]
    Y -->|Yes| AB["Evaluate expression"]
    AB --> AC{"Result is finite?"}
    AC -->|No| AD["Treat as calculation error"]
    AC -->|Yes| AE["Format and display result"]
    AE --> AF["Sync expression display"]
    AD --> AG["Translate and show error"]
```

## Result label and expression rendering

```mermaid
flowchart TD
    A([Show error]) --> B["Set result text with error state"]
    C([Set result text]) --> D["Set error property"]
    D --> E["Refresh Qt style"]
    E --> F["Update label text"]
    G([Render expression]) --> H["Read canonical tokens and initialize cursor maps"]
    H --> I["Determine superscript depth for exponent tokens"]
    I --> J["Render tokens and operator glyphs"]
    J --> K["Suppress display spaces around powers and unary signs"]
    K --> L["Track canonical-to-display and display-to-canonical boundaries"]
    L --> M["Convert per-character depths into superscript ranges"]
    M --> N([Return rendered text and mappings])
```

## Cursor mapping and result formatting

```mermaid
flowchart TD
    A([Convert display cursor]) --> B["Build expression cursor mappings"]
    B --> C["Clamp display position"]
    C --> D([Return parser position])
    E([Sync display]) --> F["Render expression and get mappings"]
    F --> G["Set expression text and superscript ranges"]
    G --> H{"Parser cursor supplied?"}
    H -->|No| I["Move cursor to display end"]
    H -->|Yes| J["Clamp parser position and map to display"]
    I --> K["Set visible cursor"]
    J --> K
    L([Find inserted-token cursor]) --> M["Find common prefix before insertion"]
    M --> N{"Inserted token found after prefix?"}
    N -->|Yes| O["Return position after token"]
    N -->|No| P["Return clamped estimated position"]
    Q([Format result]) --> R{"Result equals zero?"}
    R -->|Yes| S([Return 0])
    R -->|No| T([Return up to 12 significant digits])
```
