# 🔧 Oracle Cloud Shapes Guide

## 📋 Πώς να Βρεις Διαθέσιμα Shapes

1. **Compute** → **Instances** → **Create Instance**
2. Click στο **"Change Shape"** button
3. Θα δεις όλα τα διαθέσιμα shapes για την περιοχή σου
4. Μπορείς να φιλτράρεις:
   - **AMD** (E2, E3, E4 series)
   - **Intel** (Standard2, Standard3 series)
   - **ARM** (A1 series - Ampere)
   - **Flexible** (customizable CPU/RAM)

---

## 🎯 Recommended Shapes για NBA Data Processing

### ⭐ Best Option: Flexible Shapes
**Γιατί:** Μπορείς να διαλέξεις ακριβώς πόσα cores/RAM θέλεις

#### VM.Standard.E4.Flex (AMD - Latest)
- **OCPUs**: 2-64 (customizable)
- **Memory**: 2 GB per OCPU
- **Example**: 8 OCPUs = 16 GB RAM
- **Cost**: Medium-High

#### VM.Standard.E3.Flex (AMD)
- **OCPUs**: 1-64 (customizable)
- **Memory**: 1-1024 GB (fully customizable)
- **Example**: 8 OCPUs, 32 GB RAM
- **Cost**: Medium

#### VM.Standard.A1.Flex (ARM - Ampere)
- **OCPUs**: 1-80 (customizable)
- **Memory**: 6-1024 GB (customizable)
- **Example**: 8 OCPUs, 32 GB RAM
- **Cost**: Lower (ARM είναι φθηνότερο)

---

### 💪 Fixed Shapes (Standard)

#### High Performance:
- **VM.Standard2.8**: 8 cores, 120 GB RAM (Intel)
- **VM.Standard2.4**: 4 cores, 60 GB RAM (Intel)
- **VM.Standard.E2.4**: 4 cores, 32 GB RAM (AMD)

#### Medium Performance:
- **VM.Standard2.2**: 2 cores, 30 GB RAM (Intel)
- **VM.Standard.E2.2**: 2 cores, 16 GB RAM (AMD)

---

### 🆓 Free Tier (Always Free)

#### VM.Standard.E2.1.Micro
- **OCPUs**: 1
- **Memory**: 1 GB RAM
- **Cost**: FREE (Always Free Tier)
- ⚠️ **Warning**: Πολύ αργό για data processing!
- ✅ **Good for**: Testing, learning, small scripts

**Limits:**
- 2 instances max (Always Free)
- 200 GB block storage total
- 10 TB egress per month

---

## 💡 Recommendations by Use Case

### 🚀 Fast Data Processing (Recommended)
- **Shape**: VM.Standard.E4.Flex ή VM.Standard.E3.Flex
- **OCPUs**: 8
- **Memory**: 32 GB
- **Cost**: ~$150-200/month (ανάλογα με region)

### 💰 Budget Option
- **Shape**: VM.Standard.E2.4 ή VM.Standard2.4
- **OCPUs**: 4
- **Memory**: 16-32 GB
- **Cost**: ~$50-100/month

### 🧪 Testing Only
- **Shape**: VM.Standard.E2.1.Micro
- **OCPUs**: 1
- **Memory**: 1 GB
- **Cost**: FREE
- ⚠️ Θα πάρει πολύ ώρα για data processing!

---

## 🔍 Shape Naming Convention

### Format: `VM.Standard.X.Y`

- **VM**: Virtual Machine
- **Standard**: Standard shape family
- **X**: Generation/Series
  - **E2/E3/E4**: AMD processors
  - **2/3**: Intel processors
  - **A1**: ARM processors (Ampere)
- **Y**: Size/Type
  - **1, 2, 4, 8**: Fixed cores
  - **Flex**: Flexible (customizable)

### Examples:
- `VM.Standard.E4.Flex` = AMD E4, Flexible
- `VM.Standard2.8` = Intel, 8 cores fixed
- `VM.Standard.A1.Flex` = ARM, Flexible

---

## ⚙️ How to Choose Shape

### Step 1: Check Availability
1. **Create Instance** → **Change Shape**
2. Φίλτραρε: **AMD**, **Intel**, ή **Flexible**
3. Δες τι είναι διαθέσιμο στην περιοχή σου

### Step 2: Consider Requirements
- **Data processing**: Minimum 4 cores, 16 GB RAM
- **Fast processing**: 8 cores, 32 GB RAM
- **Budget**: 4 cores, 16 GB RAM
- **Testing**: 1 core, 1 GB RAM (free)

### Step 3: Check Cost
- **Governance** → **Cost Management** → **Cost Analysis**
- Flexible shapes: Pay per OCPU/hour
- Fixed shapes: Fixed price per hour

---

## 🎯 Quick Decision Tree

```
Do you need fast processing?
├─ YES → Flexible shape (E4.Flex, E3.Flex, A1.Flex)
│         └─ 8 OCPUs, 32 GB RAM
│
└─ NO → Budget option
         ├─ 4 OCPUs, 16 GB RAM (paid)
         └─ 1 OCPU, 1 GB RAM (free - slow!)
```

---

## 💰 Cost Tips

1. **Stop instance** όταν δεν το χρειάζεσαι (saves money)
2. **Use ARM shapes** (A1.Flex) - φθηνότερα
3. **Start small** (4 cores) και scale up αν χρειάζεται
4. **Monitor usage** στο Cost Management dashboard

---

## ✅ Checklist

- [ ] Checked available shapes στο "Change Shape"
- [ ] Selected shape με minimum 4 OCPUs, 16 GB RAM
- [ ] Verified cost στο Cost Management
- [ ] Selected region με good availability
- [ ] Ready to create instance!

---

**💡 Tip**: Αν δεν βλέπεις flexible shapes, μπορεί να μην είναι διαθέσιμα στην περιοχή σου. Δοκίμασε άλλη region ή χρησιμοποίησε fixed shapes!

