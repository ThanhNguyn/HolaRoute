# Hướng dẫn cài đặt HolaRoute (`R4`)

> **Yêu cầu:** Python **≥ 3.12** (OSMnx 2.2.0 đã bỏ hỗ trợ Python 3.11).

## Cài đặt nhanh (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Cài đặt nhanh (Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Kiểm tra cài đặt

```bash
pytest
python scripts/topology/audit_topology.py --self-test
python scripts/topology/check_algorithm_inputs.py
```
