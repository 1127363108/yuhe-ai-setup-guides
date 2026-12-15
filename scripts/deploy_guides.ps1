<#
.SYNOPSIS
  Build and atomically deploy the Yuhe AI Setup Guides static site to Hong Kong origin (/srv/ai-setup-guides/current).
.EXAMPLE
  pwsh -File scripts/deploy_guides.ps1
  pwsh -File scripts/deploy_guides.ps1 -DryRun
#>
[CmdletBinding()]
param(
  [string]$SshHost = "yuhe",
  [string]$RemoteBaseDir = "/srv/ai-setup-guides",
  [ValidateRange(2, 100)]
  [int]$KeepReleases = 3,
  [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$PyExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$MkDocsExe = Join-Path $RepoRoot ".venv\Scripts\mkdocs.exe"
$PytestExe = Join-Path $RepoRoot ".venv\Scripts\pytest.exe"
$SiteDir = Join-Path $RepoRoot "site"

if (-not (Test-Path $PyExe)) {
  throw "Virtualenv not found at $PyExe. Run: uv venv .venv && uv pip install --python .venv/Scripts/python.exe -r requirements-docs.txt pytest"
}

if ($RemoteBaseDir -notmatch '^/[a-zA-Z0-9._/\-]+$') {
  throw "Invalid RemoteBaseDir: $RemoteBaseDir"
}

$ReleaseId = (Get-Date -Format "yyyyMMddHHmmss") + "-" + ([guid]::NewGuid().ToString("N").Substring(0, 8))
$RemoteTar = "/tmp/yuhe-guides-$ReleaseId.tar.gz"

# Pure single-quoted here-string: zero PowerShell variable interpolation; values passed via bash positional args.
$RemoteScript = @'
set -euo pipefail
BASE_DIR="$1"
RELEASE_ID="$2"
REMOTE_TAR="$3"
KEEP_RELEASES="$4"

if ! [[ "${KEEP_RELEASES}" =~ ^[0-9]+$ ]] || [ "${KEEP_RELEASES}" -lt 2 ]; then
  echo "ERROR: KEEP_RELEASES must be an integer >= 2 (got: ${KEEP_RELEASES})" >&2
  exit 1
fi

LOCK_FILE="${BASE_DIR}/.deploy.lock"
RELEASES_DIR="${BASE_DIR}/releases"
RELEASE_DIR="${RELEASES_DIR}/${RELEASE_ID}"
TMP_LINK="${BASE_DIR}/.current.next.${RELEASE_ID}"
CURRENT_LINK="${BASE_DIR}/current"
SWITCHED=0

mkdir -p "${RELEASES_DIR}"

cleanup() {
  rm -f "${REMOTE_TAR}" "${TMP_LINK}"
  if [ "${SWITCHED}" -eq 0 ] && [ -d "${RELEASE_DIR}" ]; then
    rm -rf -- "${RELEASE_DIR}"
  fi
}
trap cleanup EXIT

exec 9>"${LOCK_FILE}"
flock -w 30 9

mkdir -p "${RELEASE_DIR}"
tar -xzf "${REMOTE_TAR}" -C "${RELEASE_DIR}"

# Pre-switch verification before touching live symlink
test -s "${RELEASE_DIR}/index.html"
test -s "${RELEASE_DIR}/404.html"
test -s "${RELEASE_DIR}/assets/images/logo.svg"

chown -R www-data:www-data "${RELEASE_DIR}" 2>/dev/null || true
chmod -R a+rX "${RELEASE_DIR}"

# Atomic symlink swap on the same filesystem
ln -sfn "${RELEASE_DIR}" "${TMP_LINK}"
mv -Tf "${TMP_LINK}" "${CURRENT_LINK}"
SWITCHED=1

# Safe retention: explicitly protect the active release target regardless of mtime
ACTIVE_NAME="$(basename "$(readlink -f "${CURRENT_LINK}")")"
KEPT=1
cd "${RELEASES_DIR}"
while IFS= read -r entry; do
  name="${entry%/}"
  [ -z "${name}" ] && continue
  [ "${name}" = "${ACTIVE_NAME}" ] && continue
  if [ "${KEPT}" -lt "${KEEP_RELEASES}" ]; then
    KEPT=$((KEPT + 1))
  else
    rm -rf -- "${RELEASES_DIR}/${name}"
  fi
done < <(ls -1dt */ 2>/dev/null || true)

# Post-cleanup live verification
test -s "${CURRENT_LINK}/index.html"
readlink -f "${CURRENT_LINK}"
ls -la "${CURRENT_LINK}/index.html"
'@

$TarFile = $null
Push-Location $RepoRoot
try {
  Write-Host "[1/4] Building MkDocs static site (--strict --clean)..." -ForegroundColor Cyan
  & $MkDocsExe build --strict --clean
  if ($LASTEXITCODE -ne 0) { throw "mkdocs build failed with exit code $LASTEXITCODE" }

  Write-Host "[2/4] Running integrity tests (source + built site/)..." -ForegroundColor Cyan
  & $PytestExe -q
  if ($LASTEXITCODE -ne 0) { throw "pytest failed with exit code $LASTEXITCODE" }

  $TarFile = Join-Path $env:TEMP ("yuhe-guides-" + $ReleaseId + ".tar.gz")
  Write-Host "[3/4] Packing & verifying static archive -> $TarFile" -ForegroundColor Cyan
  tar -czf $TarFile -C $SiteDir .
  if ($LASTEXITCODE -ne 0) { throw "tar pack failed with exit code $LASTEXITCODE" }

  $ArchiveEntries = tar -tzf $TarFile
  if ($LASTEXITCODE -ne 0) { throw "tar list failed with exit code $LASTEXITCODE" }
  foreach ($required in @("./index.html", "./404.html", "./assets/images/logo.svg")) {
    if ($ArchiveEntries -notcontains $required) {
      throw "Archive missing required entry: $required"
    }
  }

  if ($DryRun) {
    $SizeMB = [Math]::Round((Get-Item $TarFile).Length / 1MB, 2)
    Write-Host "[DryRun] Archive verified ($SizeMB MB, $($ArchiveEntries.Count) entries; index.html/404.html/logo.svg present). Remote command ready for ${SshHost}:${RemoteBaseDir}." -ForegroundColor Yellow
    return
  }

  Write-Host "[4/4] Uploading & atomically switching ${SshHost}:${RemoteBaseDir}/current..." -ForegroundColor Cyan
  scp -o BatchMode=yes $TarFile "${SshHost}:${RemoteTar}"
  if ($LASTEXITCODE -ne 0) { throw "scp failed" }

  $RemoteScriptLF = ($RemoteScript -replace "`r`n", "`n").TrimStart([char]0xFEFF) + "`n"
  $RemoteScriptB64 = [System.Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($RemoteScriptLF))
  ssh -o BatchMode=yes $SshHost "printf '%s' '$RemoteScriptB64' | base64 -d | bash -s -- '$RemoteBaseDir' '$ReleaseId' '$RemoteTar' '$KeepReleases'"
  if ($LASTEXITCODE -ne 0) { throw "remote atomic swap failed" }

  Write-Host "Deploy complete: https://yuhe.win/guides/ (and api.yuhe.win/guides/, cf.yuhe.win/guides/)" -ForegroundColor Green
} finally {
  if ($TarFile -and (Test-Path $TarFile)) {
    Remove-Item -Force $TarFile -ErrorAction SilentlyContinue
  }
  Pop-Location
}
