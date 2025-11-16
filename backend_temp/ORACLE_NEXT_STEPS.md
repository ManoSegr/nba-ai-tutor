# 🚀 Oracle Cloud - Επόμενα Βήματα

## ✅ Τι Έχεις Κάνει Μέχρι Τώρα

- [x] Δημιούργησες Oracle Cloud account
- [x] Δημιούργησες VM (instance)
- [x] Configure Security List (SSH access)

---

## 📋 Επόμενα Βήματα

### 🔌 Step 1: Connect via SSH

**Από PowerShell (στον υπολογιστή σου):**

#### Αν έχεις SSH key file:
```powershell
# Change permissions (first time only)
icacls "C:\Users\Manos\.ssh\oracle_key.key" /inheritance:r
icacls "C:\Users\Manos\.ssh\oracle_key.key" /grant:r "%username%:R"

# Connect (αντικατέστησε <PUBLIC_IP> με το Public IP του instance σου)
ssh -i "C:\Users\Manos\.ssh\oracle_key.key" ubuntu@<PUBLIC_IP>
```

#### Αν χρησιμοποίησες password:
```powershell
ssh ubuntu@<PUBLIC_IP>
```

**Πού να βρεις το Public IP:**
- Oracle Console → Compute → Instances → Click στο instance σου
- Δες το **"Public IP address"** field

**First connection:**
- Θα σου πει "Are you sure you want to continue connecting?" → Type `yes`
- Αν χρησιμοποίησες key, θα μπεις αμέσως
- Αν χρησιμοποίησες password, θα σου ζητήσει password

---

### ⚙️ Step 2: Initial Setup (Στο VM)

Μετά το SSH connection, τρέξε:

```bash
# Update system
sudo apt update
sudo apt upgrade -y

# Install Python, pip, git
sudo apt install python3 python3-venv python3-pip git -y

# Verify Python
python3 --version
# Should show: Python 3.12.x or 3.10.x
```

---

### 📦 Step 3: Upload/Clone Code

#### Option A: Upload Code (Αν δεν έχεις git repo)

**Από PowerShell (στον υπολογιστή σου):**

```powershell
# Navigate to project directory
cd C:\Users\Manos\nba-ai-tutor

# Upload backend directory
scp -i "C:\Users\Manos\.ssh\oracle_key.key" -r backend ubuntu@<PUBLIC_IP>:~/nba-ai-tutor/
```

**Στο VM (μετά το upload):**

```bash
cd ~/nba-ai-tutor/backend
```

#### Option B: Clone Repository (Αν έχεις git repo)

**Στο VM:**

```bash
cd ~
git clone <YOUR_REPO_URL> nba-ai-tutor
cd nba-ai-tutor/backend
```

---

### 🐍 Step 4: Setup Virtual Environment

**Στο VM:**

```bash
# Make sure you're in backend directory
cd ~/nba-ai-tutor/backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# You should see (venv) in your prompt now
```

---

### 📚 Step 5: Install Python Dependencies

**Στο VM (με venv activated):**

```bash
# Upgrade pip
pip install --upgrade pip

# Install required packages
pip install pandas numpy requests beautifulsoup4 nba-api
```

**Verify installation:**
```bash
python3 -c "import pandas, numpy, requests; print('OK!')"
```

---

### 📥 Step 6: Download NBA Data

**Στο VM (με venv activated):**

```bash
# Set data directory (optional)
export NBA_DATA_DIR=~/FYP_Final/nba_data/datasets
mkdir -p $NBA_DATA_DIR

# Run download script
cd ~/nba-ai-tutor/backend
source venv/bin/activate  # Make sure venv is activated
python3 download_data_on_cloud.py
```

**Expected output:**
- Downloads data from GitHub (2010-2025)
- All data types: matchups, datanba, nbastats, pbpstats, shotdetail, cdnnba, nbastatsv3
- This may take 30-60 minutes depending on your connection

---

### 🚀 Step 7: Run Data Collection

**Στο VM (με venv activated):**

```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate  # Make sure venv is activated
python3 create_comprehensive_training_data_parallel.py
```

**What to expect:**
- Script will use multiprocessing (uses all CPU cores)
- Progress updates every 50 players
- May take several hours depending on data size
- Final output: `training_data_comprehensive.json`

---

### 💻 Step 8: Run in Background (Optional)

Αν θέλεις να κλείσεις το SSH αλλά να συνεχίσει το script:

**Στο VM:**

```bash
# Install screen (terminal multiplexer)
sudo apt install screen -y

# Start screen session
screen -S nba_collection

# Run script
source venv/bin/activate
python3 create_comprehensive_training_data_parallel.py

# Detach from screen: Press Ctrl+A, then D
# (Script continues running in background)

# Reattach later: screen -r nba_collection
```

---

## 📝 Quick Command Reference

### Connect to VM:
```powershell
ssh -i "C:\Users\Manos\.ssh\oracle_key.key" ubuntu@<PUBLIC_IP>
```

### Setup (first time):
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-venv python3-pip git -y
```

### Project Setup:
```bash
cd ~/nba-ai-tutor/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install pandas numpy requests beautifulsoup4 nba-api
```

### Run Scripts:
```bash
source venv/bin/activate
python3 download_data_on_cloud.py
python3 create_comprehensive_training_data_parallel.py
```

---

## 🐛 Common Issues

### Problem: "Permission denied (publickey)"
**Solution:**
```powershell
# Fix key permissions on Windows
icacls "C:\Users\Manos\.ssh\oracle_key.key" /inheritance:r
icacls "C:\Users\Manos\.ssh\oracle_key.key" /grant:r "%username%:R"
```

### Problem: "ModuleNotFoundError"
**Solution:**
```bash
# Make sure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install pandas numpy requests beautifulsoup4 nba-api
```

### Problem: SSH connection timeout
**Solution:**
1. Verify Security List has SSH rule (port 22)
2. Check instance has Public IP
3. Wait 1-2 minutes after adding Security List rule

---

## ✅ Checklist

- [ ] Connected via SSH
- [ ] Installed Python, pip, git
- [ ] Uploaded/cloned code
- [ ] Created virtual environment
- [ ] Installed Python dependencies
- [ ] Downloaded NBA data
- [ ] Started data collection script

---

## 📚 Full Guides

- **Main Setup Guide**: `backend/ORACLE_CLOUD_SETUP_GUIDE.md`
- **Security List Guide**: `backend/ORACLE_SECURITY_LIST_GUIDE.md`
- **SSH Rule Guide**: `backend/ORACLE_SSH_RULE_STEP_BY_STEP.md`

---

**🎉 Ready to go!** Start with Step 1 (Connect via SSH)!

