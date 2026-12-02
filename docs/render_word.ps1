$ErrorActionPreference = 'Stop'
$reportDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$qaDir = Join-Path (Split-Path -Parent $reportDir) '.report-qa'
New-Item -ItemType Directory -Force -Path $qaDir | Out-Null
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $document = $word.Documents.Open((Join-Path $reportDir 'Bao_cao_tien_do_Nhom13.docx'))
    foreach ($styleId in @(-20, -21)) {
        $navStyle = $document.Styles.Item($styleId)
        $navStyle.Font.Name = 'Times New Roman'
        $navStyle.Font.Size = 12
        $navStyle.ParagraphFormat.LineSpacingRule = 0
        $navStyle.ParagraphFormat.SpaceAfter = 3
        $navStyle.ParagraphFormat.SpaceBefore = 0
    }
    $document.Fields.Update() | Out-Null
    foreach ($toc in $document.TablesOfContents) { $toc.Update() }
    $document.Repaginate()
    $document.Fields.Update() | Out-Null
    foreach ($field in $document.Fields) { if ($field.Type -eq 12) { $field.Update() | Out-Null } }
    foreach ($toc in $document.TablesOfContents) { $toc.Update() }
    foreach ($figures in $document.TablesOfFigures) { $figures.Update() }
    $document.Repaginate()
    foreach ($toc in $document.TablesOfContents) {
        $toc.Range.ParagraphFormat.LineSpacingRule = 0
        $toc.Range.ParagraphFormat.SpaceAfter = 3
        $toc.Range.ParagraphFormat.SpaceBefore = 0
    }
    $document.Repaginate()
    foreach ($toc in $document.TablesOfContents) { $toc.UpdatePageNumbers() }
    foreach ($figures in $document.TablesOfFigures) { $figures.UpdatePageNumbers() }
    $document.Save()
    $document.ExportAsFixedFormat((Join-Path $qaDir 'report.pdf'), 17)
    $document.Close()
} finally {
    $word.Quit()
}
Write-Output 'Word fields updated and PDF rendered.'
