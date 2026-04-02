' constants.bas — Const declarations
' Demonstrates: module-level and procedure-level constants

' Module-level constants
Const APP_NAME As String = "VB6 Demo App"
Const VERSION As Double = 1.5
Const MAX_RETRIES As Integer = 3
Const DEBUG_MODE As Boolean = False

Sub DemoConstants()
    ' Procedure-level constant
    Const PI As Double = 3.14159265358979

    Dim radius As Double
    radius = 5.0

    Dim area As Double
    area = PI * radius * radius

    MsgBox APP_NAME & " v" & VERSION & Chr(13) & "Circle area: " & area
End Sub
