import os
import collections

ledger_path = r'C:\Users\toome\Desktop\SovereignCore\state_matrix.ledger'
report_path = r'C:\Users\toome\Desktop\SovereignCore\audit_report.txt'
signal_path = r'C:\Users\toome\Desktop\SovereignCore\recalibrate.sig'

def run_audit():
    if not os.path.exists(ledger_path): return
    
    with open(ledger_path, 'r') as f:
        lines = f.readlines()
        
    # Calculate Confidence Score (Uniqueness of lines)
    total = len(lines)
    unique = len(set(lines))
    confidence = (unique / total) * 100 if total > 0 else 100
    
    # Generate Report
    with open(report_path, 'w') as f:
        f.write(f"--- Audit Summary ---\nConfidence Score: {confidence:.2f}%\nEntries Analyzed: {total}\n")
    
    # Trigger Re-calibration if score drops below 30%
    if confidence < 30:
        with open(signal_path, 'w') as f:
            f.write("RECALIBRATE")

if __name__ == "__main__":
    run_audit()
