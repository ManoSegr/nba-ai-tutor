# Oracle Cloud Infrastructure (OCI) Setup Guide

## 📋 Overview
Οδηγός για setup VM στο Oracle Cloud Infrastructure για να τρέξεις τα NBA data collection scripts.

---

## 🚀 Step 1: Create Compute Instance (VM)

### 1.1 Login στο Oracle Cloud Console
- Πήγαινε: https://cloud.oracle.com/
- Login με τον λογαριασμό σου

### 1.2 Create Instance
1. **Menu** → **Compute** → **Instances**
2. Κάνε click **"Create Instance"**

### 1.3 Instance Configuration

#### Basic Information:
- **Name**: `nba-ai-tutor` (ή ό,τι θέλεις)
- **Placement**: Αφήσε default (ή διάλεξε region κοντά σου)

#### Image:
- **Image**: **Canonical Ubuntu** → **Ubuntu 24.04** (ή 22.04)
- **Image build**: Latest

#### Shape (Instance Type):

**Πώς να βρεις διαθέσιμα shapes:**
1. Στο **Create Instance** page, click στο **"Change Shape"** button
2. Θα δεις όλα τα διαθέσιμα shapes για την περιοχή σου
3. Μπορείς να φιλτράρεις: **AMD**, **Intel**, **Flexible**, κλπ.

**Recommended Shapes (από πιο ισχυρό προς πιο απλό):**

##### Option 1: Flexible Shapes (Best - Customizable)
- **VM.Standard.E4.Flex** (AMD)
  - **OCPUs**: 2-64 (εσύ διάλεξε 4-8)
  - **Memory**: 2 GB per OCPU (π.χ. 8 OCPUs = 16 GB RAM)
- **VM.Standard.E3.Flex** (AMD)
  - **OCPUs**: 1-64
  - **Memory**: 1-1024 GB (customizable)
- **VM.Standard.A1.Flex** (ARM - Ampere)
  - **OCPUs**: 1-80
  - **Memory**: 6-1024 GB

##### Option 2: Fixed Shapes (Standard)
- **VM.Standard2.8** (Intel, 8 cores, 120 GB RAM)
- **VM.Standard2.4** (Intel, 4 cores, 60 GB RAM)
- **VM.Standard2.2** (Intel, 2 cores, 30 GB RAM)
- **VM.Standard.E2.4** (AMD, 4 cores, 32 GB RAM)
- **VM.Standard.E2.2** (AMD, 2 cores, 16 GB RAM)

##### Option 3: Free Tier (Always Free)
- **VM.Standard.E2.1.Micro** (1 OCPU, 1 GB RAM)
  - ⚠️ **Πολύ αργό** για data processing
  - Καλό μόνο για testing

**Σύσταση:**
- **Minimum για data processing**: 4 OCPUs, 16 GB RAM
- **Recommended**: 8 OCPUs, 32 GB RAM
- **Budget option**: 4 OCPUs, 16 GB RAM
- **Free tier**: 1 OCPU, 1 GB RAM (πολύ αργό, μόνο για testing)

#### Networking:
- **Virtual Cloud Network (VCN)**: Create new VCN (αν δεν έχεις)
- **Subnet**: Create new public subnet
- **Public IP**: ✅ **Assign a public IPv4 address** (IMPORTANT!)

#### SSH Keys:
- **Add SSH keys**: 
  - Option 1: **Generate a key pair for me** (download το private key!)
  - Option 2: **Paste SSH keys** (αν έχεις ήδη key pair)

#### Boot Volume:
- **Size**: **100 GB** (minimum, για τα data)
- **Volume Performance**: **Balanced** (default)

### 1.4 Create Instance
- Κάνε click **"Create"**
- Περίμενε 1-2 λεπτά να γίνει ready

---

## 🔑 Step 2: Get Connection Info

### 2.1 Get Public IP
1. **Compute** → **Instances** → Click στο instance σου
2. Κάνε copy το **Public IP address**

### 2.2 Get SSH Key
- Αν έκανες "Generate a key pair", κατέβασε το `.key` file
- Save το σε safe location (π.χ. `C:\Users\Manos\.ssh\oracle_key.key`)

### 2.3 Default Username
- **Ubuntu**: `ubuntu`
- **Oracle Linux**: `opc`

---

## 🔌 Step 3: Connect via SSH

### 3.1 From PowerShell (Windows)

#### Αν έχεις SSH key file:
```powershell
# Change permissions (first time only)
icacls "C:\Users\Manos\.ssh\oracle_key.key" /inheritance:r
icacls "C:\Users\Manos\.ssh\oracle_key.key" /grant:r "%username%:R"

# Connect
ssh -i "C:\Users\Manos\.ssh\oracle_key.key" ubuntu@<PUBLIC_IP>
```

#### Αν χρησιμοποίησες password:
```powershell
ssh ubuntu@<PUBLIC_IP>
```

### 3.2 First Connection
- Θα σου πει "Are you sure you want to continue connecting?" → Type `yes`
- Αν χρησιμοποίησες key, θα μπεις αμέσως
- Αν χρησιμοποίησες password, θα σου ζητήσει password

---

## ⚙️ Step 4: Initial Setup

### 4.1 Update System
```bash
sudo apt update
sudo apt upgrade -y
```

### 4.2 Install Dependencies
```bash
sudo apt install python3 python3-venv python3-pip git -y
```

### 4.3 Verify Python
```bash
python3 --version
# Should show: Python 3.12.x or 3.10.x
```

---

## 📦 Step 5: Setup Project

### 5.1 Clone Repository (Option 1 - Recommended)
```bash
cd ~
git clone <YOUR_REPO_URL> nba-ai-tutor
cd nba-ai-tutor/backend
```

### 5.2 Upload Code (Option 2 - Manual)
Αν δεν έχεις git repo, μπορείς να ανεβάσεις τον κώδικα με SCP:

**From PowerShell (local):**
```powershell
# Upload entire backend directory
scp -i "C:\Users\Manos\.ssh\oracle_key.key" -r backend ubuntu@<PUBLIC_IP>:~/nba-ai-tutor/
```

### 5.3 Create Virtual Environment
```bash
cd ~/nba-ai-tutor/backend
python3 -m venv venv
source venv/bin/activate
```

### 5.4 Install Python Dependencies
```bash
# Make sure venv is activated (should see (venv) in prompt)
pip install --upgrade pip
pip install pandas numpy requests beautifulsoup4 nba-api
```

---

## 📥 Step 6: Download NBA Data

### 6.1 Set Data Directory (Optional)
```bash
export NBA_DATA_DIR=~/FYP_Final/nba_data/datasets
mkdir -p $NBA_DATA_DIR
```

### 6.2 Run Download Script
```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate
python3 download_data_on_cloud.py
```

**Expected output:**
- Downloads data from GitHub (2010-2025)
- All data types: matchups, datanba, nbastats, pbpstats, shotdetail, cdnnba, nbastatsv3

---

## 🚀 Step 7: Run Data Collection

### 7.1 Run Collection Script
```bash
cd ~/nba-ai-tutor/backend
source venv/bin/activate
python3 create_comprehensive_training_data_parallel.py
```

### 7.2 Monitor Progress
- Το script θα τρέξει με multiprocessing (χρησιμοποιεί όλα τα cores)
- Progress updates κάθε 50 players
- Μπορεί να πάρει ώρες ανάλογα με τα data

### 7.3 Run in Background (Optional)
Αν θέλεις να κλείσεις το SSH:

```bash
# Install screen (terminal multiplexer)
sudo apt install screen -y

# Start screen session
screen -S nba_collection

# Run script
source venv/bin/activate
python3 create_comprehensive_training_data_parallel.py

# Detach: Press Ctrl+A, then D
# Reattach later: screen -r nba_collection
```

---

## 🔒 Step 8: Security (Important!)

### 8.1 Firewall Rules (Security Lists)

Oracle Cloud χρησιμοποιεί **Security Lists** για firewall rules. Πρέπει να επιτρέψεις SSH (port 22).

#### Method 1: Via VCN (Recommended)

1. **Menu (☰)** → **Networking** → **Virtual Cloud Networks**
2. Click στο **VCN** που χρησιμοποιεί το instance σου
   - Αν δεν ξέρεις ποιο, πήγαινε στο instance → **Networking** tab → δες το VCN name
3. Στο left sidebar, click **"Security Lists"**
4. Θα δεις μια λίστα με security lists (συνήθως "Default Security List for VCN...")
5. Click στο **default security list** (ή αυτό που χρησιμοποιεί το subnet σου)
6. Click **"Add Ingress Rules"** button
7. Συμπλήρωσε:
   - **Source Type**: `CIDR`
   - **Source CIDR**: `0.0.0.0/0` (ή το IP σου για ασφάλεια)
   - **IP Protocol**: `TCP`
   - **Destination Port Range**: `22`
   - **Description**: `Allow SSH`
8. Click **"Add Ingress Rules"**

#### Method 2: Via Instance (Alternative)

1. **Menu (☰)** → **Compute** → **Instances**
2. Click στο instance σου
3. Scroll down → **"Primary VNIC"** section
4. Click στο **Subnet** link
5. Click στο **Security List** link
6. Click **"Add Ingress Rules"** και ακολούθησε τα ίδια βήματα

#### Method 3: Via Subnet Directly

1. **Menu (☰)** → **Networking** → **Virtual Cloud Networks**
2. Click στο VCN σου
3. **Subnets** → Click στο subnet που χρησιμοποιεί το instance
4. Scroll down → **"Security Lists"** section
5. Click στο security list
6. Click **"Add Ingress Rules"**

#### Εάν Δεν Βλέπεις "Security Lists"

Αν δεν βλέπεις το "Security Lists" στο left sidebar:

1. **Menu (☰)** → **Networking** → **Virtual Cloud Networks**
2. Click στο VCN σου
3. Στο top menu, δες αν υπάρχει **"Resources"** dropdown → **"Security Lists"**
4. Ή πήγαινε: **Menu (☰)** → **Networking** → **Security Lists** (direct link)

#### Verify Security List

Μετά το configuration, verify:
- **Ingress Rules** → Θα πρέπει να βλέπεις rule με:
  - Source: `0.0.0.0/0` (ή το IP σου)
  - Protocol: `TCP`
  - Port: `22`

### 8.2 SSH Key Security
- **NEVER** share το private key
- Keep το key file safe
- Αν χάσεις το key, θα χρειαστεί να δημιουργήσεις νέο instance

---

## 💰 Step 9: Cost Management

### 9.1 Free Tier
Oracle Cloud έχει **Always Free Tier**:
- **2 VM.Standard.E2.1.Micro instances** (1 OCPU, 1 GB RAM each)
- **200 GB block storage**
- **10 TB egress per month**

### 9.2 Paid Resources
Αν χρησιμοποιείς paid instance (π.χ. 8 cores):
- **Stop instance** όταν δεν το χρειάζεσαι
- **Terminate instance** αν τελειώσεις
- Monitor costs στο **Billing & Cost Management**

### 9.3 Stop Instance
```bash
# From Oracle Console:
# Compute → Instances → Click instance → Stop
```

---

## 🐛 Troubleshooting

### Problem: Cannot Enable Public IP / "Public IP assignment is not allowed"

Αυτό συμβαίνει όταν το **subnet δεν είναι public** ή λείπει **Internet Gateway**. Ακολούθησε τα παρακάτω:

#### Solution 1: Check Subnet Configuration

1. **Networking** → **Virtual Cloud Networks** → Click στο VCN σου
2. **Subnets** → Click στο subnet που χρησιμοποιείς
3. Ελέγξε:
   - **Subnet Type**: Πρέπει να είναι **"Regional"** ή **"Public Subnet"**
   - **Subnet Access**: Πρέπει να λέει **"Public Subnet"**

#### Solution 2: Create Internet Gateway (αν λείπει)

1. **Networking** → **Virtual Cloud Networks** → Click στο VCN σου
2. **Internet Gateways** → **Create Internet Gateway**
   - **Name**: `internet-gateway` (ή ό,τι θέλεις)
   - Κάνε click **"Create Internet Gateway"**
3. **Enable** το Internet Gateway (click στο gateway → **Enable**)

#### Solution 3: Configure Route Table

1. **Networking** → **Virtual Cloud Networks** → Click στο VCN σου
2. **Route Tables** → Click στο route table που χρησιμοποιεί το subnet σου
3. **Route Rules** → **Add Route Rules**:
   - **Target Type**: Internet Gateway
   - **Destination CIDR Block**: `0.0.0.0/0`
   - **Target Internet Gateway**: Επίλεξε το Internet Gateway που δημιούργησες
   - **Description**: Default route to internet
4. Κάνε click **"Add Route Rules"**

#### Solution 4: Recreate Subnet as Public (αν τίποτα δεν δουλεύει)

Αν το subnet είναι private, μπορείς να δημιουργήσεις νέο public subnet:

1. **Networking** → **Virtual Cloud Networks** → Click στο VCN σου
2. **Subnets** → **Create Subnet**:
   - **Name**: `public-subnet`
   - **Subnet Type**: **Regional**
   - **CIDR Block**: `10.0.1.0/24` (ή άλλο αν υπάρχει ήδη)
   - **Route Table**: Επίλεξε route table με Internet Gateway
   - **Subnet Access**: **Public Subnet**
   - **DHCP Options**: Default
3. Κάνε click **"Create Subnet"**
4. **Τώρα** δημιούργησε νέο instance με αυτό το subnet

#### Solution 5: Check Quota Limits

Αν έχεις φτάσει το όριο public IPs:

1. **Governance & Administration** → **Service Limits**
2. Search για **"Public IPs"**
3. Αν έχεις φτάσει το όριο, πρέπει να:
   - Delete unused instances με public IPs
   - Ή request quota increase

#### Quick Fix: Use Existing Public Subnet

Αν έχεις ήδη public subnet:

1. **Compute** → **Instances** → **Create Instance**
2. Στο **Networking** section:
   - **Virtual Cloud Network**: Επίλεξε το VCN σου
   - **Subnet**: Επίλεξε **public subnet** (όχι private)
   - **Public IP**: Τώρα θα μπορείς να το ενεργοποιήσεις ✅

---

### Problem: Cannot connect via SSH
**Solution:**
1. Check Security List rules (allow port 22)
2. Verify Public IP is assigned
3. Check SSH key permissions: `chmod 600 oracle_key.key`

### Problem: "Permission denied (publickey)"
**Solution:**
```bash
# On local Windows:
icacls "C:\Users\Manos\.ssh\oracle_key.key" /inheritance:r
icacls "C:\Users\Manos\.ssh\oracle_key.key" /grant:r "%username%:R"
```

### Problem: Out of disk space
**Solution:**
```bash
# Check disk usage
df -h

# Clean apt cache
sudo apt clean

# Remove old kernels (if needed)
sudo apt autoremove -y
```

### Problem: Script fails with "ModuleNotFoundError"
**Solution:**
```bash
# Make sure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
# OR manually:
pip install pandas numpy requests beautifulsoup4 nba-api
```

---

## 📝 Quick Reference

### Essential Commands:
```bash
# Connect
ssh -i "path/to/key.key" ubuntu@<PUBLIC_IP>

# Setup
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-venv python3-pip git -y

# Project
cd ~/nba-ai-tutor/backend
python3 -m venv venv
source venv/bin/activate
pip install pandas numpy requests beautifulsoup4 nba-api

# Run
python3 download_data_on_cloud.py
python3 create_comprehensive_training_data_parallel.py
```

### Useful Links:
- **Oracle Cloud Console**: https://cloud.oracle.com/
- **Documentation**: https://docs.oracle.com/en-us/iaas/Content/Compute/Concepts/computeoverview.htm
- **Pricing Calculator**: https://www.oracle.com/cloud/cost-estimator.html

---

## ✅ Checklist

- [ ] Created Oracle Cloud account
- [ ] Created Compute Instance (VM)
- [ ] Configured Security List (SSH port 22)
- [ ] Downloaded/configured SSH key
- [ ] Connected via SSH
- [ ] Installed Python, pip, git
- [ ] Cloned/uploaded project code
- [ ] Created virtual environment
- [ ] Installed Python dependencies
- [ ] Downloaded NBA data
- [ ] Started data collection script

---

**🎉 Ready to go!** Αν έχεις προβλήματα, check το Troubleshooting section ή ρώτα!

