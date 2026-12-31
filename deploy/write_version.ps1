# 판 번호 기록(T-229 · 소유자 12-31 11:48 "추천 수용, T-229는 다음 zip 때 넣어") — build.bat 이 부른다.
#   가장 최근 '[R번호]' 커밋의 번호 + 지금 커밋 → VERSION.txt(배포 코드 폴더 · exe 옆).
#   업데이트.bat(update.ps1)이 설치된 VERSION.txt 와 비교해 옛 판이면 덮어쓰지 않는다.
#   번호를 못 찾으면(git 없음·[R번호] 커밋 없음) 종료코드 1 = 빌드 멈춤(판을 모르는 zip 을 만들지 않음).
# 종료코드: 0 = 씀 · 1 = 못 씀(이유 표시)
param(
    [Parameter(Mandatory = $true)][string]$Out,   # 쓸 파일(예: dist\coupang-analytics\VERSION.txt)
    [string]$Repo = ''                            # git 저장소(기본 = 이 스크립트의 위 폴더)
)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
if (-not $Repo) { $Repo = Split-Path -Parent $PSScriptRoot }

function Fail([string]$m) { Write-Host "[판 번호 오류] $m"; exit 1 }

$ErrorActionPreference = 'Continue'
$subjects = @(& git -C $Repo log -n 500 --format=%s 2>$null)
$gitCode = $LASTEXITCODE
$head = [string](& git -C $Repo rev-parse --short=7 HEAD 2>$null)
$ErrorActionPreference = 'Stop'
if ($gitCode -ne 0 -or -not $head) { Fail "git 기록을 읽지 못했습니다($Repo)." }
$num = $null
foreach ($s in $subjects) {
    if ([string]$s -match '^\[R(\d+)\]') { $num = [int]$Matches[1]; break }
}
if ($null -eq $num) { Fail "최근 커밋 500개에 '[R번호]' 커밋이 없습니다($Repo)." }
$lines = @("build=R$num", "number=$num", "commit=$head", ("built=" + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path -LiteralPath $dir)) { Fail "폴더가 없습니다: $dir" }
[IO.File]::WriteAllLines($Out, $lines, (New-Object Text.UTF8Encoding $false))
Write-Host "  [확인] 판 번호 R$num · 커밋 $head → $Out"
exit 0
