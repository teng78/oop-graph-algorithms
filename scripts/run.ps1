param([Parameter(ValueFromRemainingArguments = $true)][string[]]$RunArgs)
$runner = Join-Path $PSScriptRoot 'run.py'
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $runner @RunArgs
} else {
    & python $runner @RunArgs
}
exit $LASTEXITCODE
