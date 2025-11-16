# 🔄 Reconnect and Resume Data Collection

## Problem
Το SSH connection έκοψε ενώ το script έτρεχε. Το script μάλλον σταμάτησε, αλλά έχει **progress tracking** οπότε μπορεί να resume!

---

## ✅ Step 1: Reconnect to VM

**Από PowerShell:**
```powershell
ssh -i "C:\Users\Manos\.ssh\oracle_key.key" ubuntu@129.159.26.151
```

---

## 🔍 Step 2: Check if Script is Still Running

**Στο VM:**
```bash
# Check if Python process is running
ps aux | grep python

# Check if the specific script is running
ps aux | grep create_comprehensive_training_data_parallel
```

**Αν βλέπεις process:**
- Το script τρέχει ακόμα! ✅
- Μπορείς να το αφήσεις να συνεχίσει
- Ή να το monitor με: `tail -f` (βλέπε Step 4)

**Αν δεν βλέπεις process:**
- Το script σταμάτησε ❌
- Πήγαινε στο Step 3 (Resume)

---

## 🔄 Step 3: Resume Script (Auto-Resume)

Το script **αυτόματα resume** από το progress file!

**Στο VM:**
```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate

# Check progress file
cat data/ml_training/comprehensive_collection_progress.json

# Resume script (it will automatically skip processed players)
python3 create_comprehensive_training_data_parallel.py
```

Το script θα:
- ✅ Διαβάσει το progress file
- ✅ Skip players που έχουν ήδη process
- ✅ Συνεχίσει από εκεί που σταμάτησε

---

## 🖥️ Step 4: Run in Background (Prevent Disconnection)

Για να μην κοπεί ξανά, τρέξε το script σε **background** με `screen`:

### Option A: Using Screen (Recommended)

**Στο VM:**
```bash
# Install screen (if not installed)
sudo apt install screen -y

# Start screen session
screen -S nba_collection

# Inside screen, run script
cd ~/nba-ai-tutor/backend
source venv/bin/activate
python3 create_comprehensive_training_data_parallel.py

# Detach from screen: Press Ctrl+A, then D
# (Script continues running in background)
```

**Reattach later:**
```bash
screen -r nba_collection
```

**List all screen sessions:**
```bash
screen -ls
```

### Option B: Using nohup

**Στο VM:**
```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate

# Run with nohup (runs in background)
nohup python3 create_comprehensive_training_data_parallel.py > collection.log 2>&1 &

# Check if running
ps aux | grep create_comprehensive_training_data_parallel

# Monitor output
tail -f collection.log
```

---

## 📊 Step 5: Monitor Progress

### Check Progress File
```bash
# View progress
cat ~/nba-ai-tutor/backend/data/ml_training/comprehensive_collection_progress.json

# Or pretty print
python3 -m json.tool ~/nba-ai-tutor/backend/data/ml_training/comprehensive_collection_progress.json
```

### Check Logs (if using nohup)
```bash
tail -f ~/nba-ai-tutor/backend/collection.log
```

### Check Process Status
```bash
# Check if running
ps aux | grep python

# Check CPU/Memory usage
top -p $(pgrep -f create_comprehensive_training_data_parallel)
```

---

## 🐛 Troubleshooting

### Problem: Script not resuming
**Solution:**
```bash
# Check if progress file exists
ls -la ~/nba-ai-tutor/backend/data/ml_training/comprehensive_collection_progress.json

# If missing, script will start from beginning
# This is OK - it will process all players
```

### Problem: "ModuleNotFoundError" after reconnect
**Solution:**
```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate
# Make sure venv is activated (should see (venv) in prompt)
```

### Problem: Connection keeps disconnecting
**Solution:**
1. Use `screen` (Option A above) - survives disconnections
2. Or use `nohup` (Option B above)
3. Check network stability

### Problem: Want to start fresh
**Solution:**
```bash
# Delete progress file (script will start from beginning)
rm ~/nba-ai-tutor/backend/data/ml_training/comprehensive_collection_progress.json

# Run script
python3 create_comprehensive_training_data_parallel.py
```

---

## ✅ Quick Checklist

- [ ] Reconnected via SSH
- [ ] Checked if script is still running
- [ ] If stopped, resumed script (auto-resume)
- [ ] Started script in screen/nohup for background
- [ ] Monitoring progress

---

## 💡 Tips

1. **Always use screen/nohup** για long-running scripts
2. **Check progress file** regularly για να δεις πόσο έχει προχωρήσει
3. **Monitor logs** για errors
4. **Don't delete progress file** αν θέλεις resume

---

**🎉 Ready!** Reconnect και resume το script!

