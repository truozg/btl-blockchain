param(
    [int]$Port = 8501
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Error "Khong tim thay .venv\Scripts\python.exe. Hay chay scripts\setup_local.ps1 truoc."
}

function Test-PortFree([int]$CandidatePort) {
    foreach ($addr in @([System.Net.IPAddress]::Any, [System.Net.IPAddress]::Loopback)) {
        $listener = $null
        try {
            $listener = [System.Net.Sockets.TcpListener]::new($addr, $CandidatePort)
            $listener.Start()
            $listener.Stop()
        } catch {
            if ($listener -ne $null) {
                try { $listener.Stop() } catch {}
            }
            return $false
        }
    }
    return $true
}

$ChosenPort = $Port
while (-not (Test-PortFree $ChosenPort) -and $ChosenPort -lt ($Port + 50)) {
    $ChosenPort++
}

if (-not (Test-PortFree $ChosenPort)) {
    Write-Error "Khong tim thay cong trong trong khoang $Port..$($Port + 50)."
}

if ($ChosenPort -ne $Port) {
    Write-Host "Cong $Port dang ban, tu dong chuyen sang cong $ChosenPort..." -ForegroundColor Yellow
}

& $Python -m streamlit run (Join-Path $Root "app\streamlit_app.py") --server.address 127.0.0.1 --server.port $ChosenPort
