# Calculator Enums

These diagrams summarize the enum values used to represent calculator modes,
operations, and error categories.

## `AngleMode`

```mermaid
classDiagram
    class AngleMode {
        <<enumeration>>
        DEGREE : DEG
        RADIAN : RAD
    }
```

## `MathFunction`

```mermaid
classDiagram
    class MathFunction {
        <<enumeration>>
        SIN : sin
        COS : cos
        TAN : tan
        ASIN : asin
        ACOS : acos
        ATAN : atan
        LN : ln
        LOG : log
        EXPONENTIAL : e^x
        SQRT : sqrt
        ROOT_SYMBOL : √
        ROOT_X : √x
        SQUARE : x²
        CUBE : x³
        RECIPROCAL : 1/x
    }
```

## `ErrorType`

```mermaid
classDiagram
    class ErrorType {
        <<enumeration>>
        DIV_ZERO : DIV_ZERO
        DOMAIN_ERROR : DOMAIN_ERROR
        SYNTAX_ERROR : SYNTAX_ERROR
        EMPTY_INPUT : EMPTY_INPUT
        NON_NUMERIC_INPUT : NON_NUMERIC_INPUT
        NO_SOLUTION : NO_SOLUTION
        INVALID_INPUT : INVALID_INPUT
    }
```

## `CalculusOperation`

```mermaid
classDiagram
    class CalculusOperation {
        <<enumeration>>
        DERIVATIVE : DERIVATIVE
        INTEGRAL : INTEGRAL
    }
```
