from log_io import load_logs

logs = load_logs("finns_inte.log")
print(logs)
print(f"Antal loggar: {len(logs)}")