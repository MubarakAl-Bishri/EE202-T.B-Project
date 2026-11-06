# Application Entry Point

The application startup, calculator window, and rich expression editor are
shown as separate flows for reliable Markdown rendering.

## Application startup

```mermaid
flowchart TD
    A([Run main.py]) --> B["Create QApplication from command-line arguments"]
    B --> C["Set application name"]
    C --> D["Create CalculatorWindow"]
    D --> E["Show calculator window"]
    E --> F["Start Qt event loop"]
    F --> G([Return application exit code])
```

## `CalculatorWindow` initialization

```mermaid
flowchart TD
    A([Create CalculatorWindow]) --> B["Initialize QMainWindow"]
    B --> C["Create generated UI and build widgets"]
    C --> D["Replace expression input with rich-text editor"]
    D --> E["Install application event filter"]
    E --> F["Install runtime UI refinements"]
    F --> G["Create CalculatorController and initialize it"]
    G --> H["Connect widget signals"]
    H --> I["Connect page changes to calculator focus handler"]
    I --> J["Load application stylesheet"]
    J --> K([Window ready])
```

## Rich expression editor and caret

```mermaid
flowchart TD
    A([Construct RichExpressionEdit]) --> B["Disable rich-text entry and wrapping"]
    B --> C["Set display size, margins, and hidden native caret"]
    C --> D["Initialize superscript ranges and script cursor state"]
    D --> E["Create animated caret overlay"]
    E --> F["Connect cursor, selection, and text changes to caret update"]
    F --> G([Editor ready])
    H([Update caret]) --> I{"Caret overlay exists?"}
    I -->|No| R([Return])
    I -->|Yes| J{"Text selection active?"}
    J -->|Yes| K["Hide overlay"]
    K --> R
    J -->|No| L["Find cursor rectangle and current superscript depth"]
    L --> M["Calculate caret size and vertical offset"]
    M --> N["Position, show, and raise overlay"]
    N --> R
    O([Set superscript ranges]) --> P["Apply superscript formatting to each range"]
    P --> Q["Restore cursor and refresh caret"]
```

## Keyboard, mouse, and cursor interaction

```mermaid
flowchart TD
    A([Key pressed in editor]) --> B{"Enter or Return?"}
    B -->|Yes| C["Emit calculate request and accept event"]
    B -->|No| D["Pass event to QTextEdit"]
    E([Mouse press]) --> F["Reset vertical script-navigation state"]
    F --> G["Pass event to QTextEdit"]
    H([Move cursor vertically]) --> I{"Moving up?"}
    I -->|Yes| J["Find nearest deeper superscript range"]
    J --> K{"Candidate found?"}
    K -->|No| R([Return])
    K -->|Yes| L["Save current position and depth"]
    L --> M["Move cursor into superscript"]
    I -->|No| N{"Saved vertical position exists?"}
    N -->|Yes| O["Restore previous position and depth"]
    O --> R
    N -->|No| P["Find current superscript range"]
    P --> Q{"Range found?"}
    Q -->|Yes| S["Move cursor to parent script level"]
    Q -->|No| R
    S --> R
```

## Window event handling and UI actions

```mermaid
flowchart TD
    A([Application event]) --> B{"Key press in active calculator window?"}
    B -->|No| C["Pass event to base event filter"]
    B -->|Yes| D{"Calculator page active and event belongs to window?"}
    D -->|No| C
    D -->|Yes| E{"Alt modifier pressed?"}
    E -->|Yes| C
    E -->|No| F{"Select all shortcut?"}
    F -->|Yes| G["Focus editor and select expression"]
    F -->|No| H{"Backspace or Delete?"}
    H -->|Yes| I["Clear selection or delete backward/forward"]
    H -->|No| J{"Calculate, cursor, or script-navigation key?"}
    J -->|Yes| K["Dispatch matching action"]
    J -->|No| L["Translate supported key to calculator token"]
    L --> M{"Token supported?"}
    M -->|No| C
    M -->|Yes| N["Insert token through controller"]
    G --> O["Focus editor and accept event"]
    I --> O
    K --> O
    N --> O
```

## Signal wiring

```mermaid
flowchart TD
    A([Connect signals]) --> B["Map keypad button names to parser tokens"]
    B --> C["Disable keypad focus"]
    C --> D["Connect keypad buttons to token insertion"]
    D --> E["Connect clear, delete, sign, and calculate buttons"]
    E --> F["Connect cursor buttons to cursor movement"]
    F --> G["Connect degree and radian toggles"]
    H([UI action]) --> I{"Action type?"}
    I -->|Token| J["Forward token and cursor to controller"]
    I -->|Clear| K["Call controller clear handler"]
    I -->|Delete| L["Call controller delete handler"]
    I -->|Sign| M["Call controller sign-toggle handler"]
    I -->|Calculate| N["Call controller calculation handler"]
    I -->|Angle mode| O["Update controller angle mode when selected"]
```
