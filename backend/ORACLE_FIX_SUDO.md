# 🔧 Fix: sudo command not found

## Problem
Όταν τρέχεις `sudo apt update`, παίρνεις error: `sudo: command not found`

## Solution

### Step 1: Check if sudo exists
```bash
which sudo
```

### Step 2: If sudo doesn't exist, install it

#### Option A: As root user
```bash
# Switch to root
su -

# Install sudo
apt update
apt install sudo -y

# Add your user to sudo group
usermod -aG sudo ubuntu

# Exit root
exit
```

#### Option B: If you have root access via another method
```bash
# Try without sudo first
apt update
apt install sudo -y
```

### Step 3: Verify sudo works
```bash
sudo whoami
# Should output: root
```

### Step 4: Continue with setup
```bash
sudo apt update
sudo apt upgrade -y
sudo apt install python3 python3-venv python3-pip git -y
```

---

## Alternative: Use commands without sudo (if you're root)

Αν είσαι ήδη root user, μπορείς να τρέξεις commands χωρίς sudo:

```bash
# Check if you're root
whoami
# If output is "root", you don't need sudo

# Run commands without sudo
apt update
apt upgrade -y
apt install python3 python3-venv python3-pip git -y
```

---

## Fix the ~ character issue

Αν βλέπεις `~` στο τέλος των εντολών, αυτό είναι paste issue. 

**Solution:**
- Type commands manually (don't paste)
- Ή clear terminal: `clear` και ξαναπροσπάθησε

---

## Quick Fix Commands

```bash
# Check if you're root
whoami

# If root, run:
apt update
apt upgrade -y
apt install python3 python3-venv python3-pip git sudo -y

# If not root, try:
su -
# (Enter root password if asked)
apt update
apt install sudo -y
usermod -aG sudo ubuntu
exit
```

