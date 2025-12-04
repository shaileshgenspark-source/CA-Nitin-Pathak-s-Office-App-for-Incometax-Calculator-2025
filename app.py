import streamlit as st
import pandas as pd
import plotly.express as px

# -----------------------------------------------------------------------------
# Configuration & Constants for FY 2024-25 (AY 2025-26)
# -----------------------------------------------------------------------------
st.set_page_config(page_title="CA Nitin Pathak's Office App for Incometax Calculator 2025", layout="wide")

# Standard Deductions
STD_DEDUCTION_OLD = 50000
STD_DEDUCTION_NEW = 75000  # Increased in Budget 2024

# Surcharge Limits
SURCHARGE_LIMIT_1 = 5000000   # 50 Lakhs
SURCHARGE_LIMIT_2 = 10000000  # 1 Crore
SURCHARGE_LIMIT_3 = 20000000  # 2 Crores
SURCHARGE_LIMIT_4 = 50000000  # 5 Crores

# Cess Rate
CESS_RATE = 0.04

# -----------------------------------------------------------------------------
# Core Tax Calculation Functions
# -----------------------------------------------------------------------------

def calculate_tax_old_regime(taxable_income, age):
    """
    Calculates tax based on Old Regime Slabs for FY 2024-25.
    """
    tax = 0
    
    # Determine Basic Exemption Limit based on Age
    if age >= 80:
        exemption_limit = 500000
    elif age >= 60:
        exemption_limit = 300000
    else:
        exemption_limit = 250000
        
    # Slab Calculation
    remaining_income = taxable_income - exemption_limit
    
    if remaining_income <= 0:
        return 0

    # Slab: 2.5L/3L/5L to 5L @ 5%
    if age < 60:
        slab_size = 250000 # 5L - 2.5L
    elif age >= 60 and age < 80:
        slab_size = 200000 # 5L - 3L
    else:
        slab_size = 0      # 5L - 5L (Nil for Super Senior)

    if remaining_income > 0 and slab_size > 0:
        taxable_at_5 = min(remaining_income, slab_size)
        tax += taxable_at_5 * 0.05
        remaining_income -= taxable_at_5
    
    # Slab: 5L to 10L @ 20%
    if remaining_income > 0:
        taxable_at_20 = min(remaining_income, 500000) # 10L - 5L
        tax += taxable_at_20 * 0.20
        remaining_income -= taxable_at_20
        
    # Slab: > 10L @ 30%
    if remaining_income > 0:
        tax += remaining_income * 0.30
        
    # Rebate u/s 87A (Old Regime: Income <= 5L, Rebate up to 12,500)
    if taxable_income <= 500000:
        tax = 0
        
    return tax

def calculate_tax_new_regime(taxable_income):
    """
    Calculates tax based on New Regime Slabs (Budget 2024) for FY 2024-25.
    Slabs:
    0-3L: Nil
    3-7L: 5%
    7-10L: 10%
    10-12L: 15%
    12-15L: 20%
    >15L: 30%
    """
    tax = 0
    remaining_income = taxable_income - 300000 # Exempt up to 3L
    
    if remaining_income <= 0:
        return 0
        
    # 3L to 7L @ 5% (Range: 4L)
    taxable_at_5 = min(remaining_income, 400000)
    tax += taxable_at_5 * 0.05
    remaining_income -= taxable_at_5
    
    # 7L to 10L @ 10% (Range: 3L)
    if remaining_income > 0:
        taxable_at_10 = min(remaining_income, 300000)
        tax += taxable_at_10 * 0.10
        remaining_income -= taxable_at_10
        
    # 10L to 12L @ 15% (Range: 2L)
    if remaining_income > 0:
        taxable_at_15 = min(remaining_income, 200000)
        tax += taxable_at_15 * 0.15
        remaining_income -= taxable_at_15

    # 12L to 15L @ 20% (Range: 3L)
    if remaining_income > 0:
        taxable_at_20 = min(remaining_income, 300000)
        tax += taxable_at_20 * 0.20
        remaining_income -= taxable_at_20
        
    # Above 15L @ 30%
    if remaining_income > 0:
        tax += remaining_income * 0.30
        
    # Rebate u/s 87A (New Regime: Income <= 7L, Rebate up to 25,000)
    if taxable_income <= 700000:
        tax = 0
        
    return tax

def calculate_surcharge(tax, income, regime="old"):
    """Calculates Surcharge based on Total Income."""
    rate = 0
    if income > SURCHARGE_LIMIT_4: # > 5 Cr
        rate = 0.25 if regime == "new" else 0.37
    elif income > SURCHARGE_LIMIT_3: # > 2 Cr
        rate = 0.25
    elif income > SURCHARGE_LIMIT_2: # > 1 Cr
        rate = 0.15
    elif income > SURCHARGE_LIMIT_1: # > 50 L
        rate = 0.10
        
    return tax * rate

# -----------------------------------------------------------------------------
# User Interface
# -----------------------------------------------------------------------------

st.title("CA Nitin Pathak's Office App for Incometax Calculator 2025")
st.markdown("""
This tool calculates your income tax liability for **Financial Year 2024-25** (Assessment Year 2025-26) 
based on the latest Budget 2024 announcements.
""")

# --- Sidebar Inputs ---
st.sidebar.header("1. Personal Details")
age = st.sidebar.number_input("Age", min_value=18, max_value=100, value=30)
residence = st.sidebar.selectbox("Residential Status", ["Resident", "Non-Resident (NRI)"])

st.sidebar.header("2. Income Details (Yearly)")
income_salary = st.sidebar.number_input("Gross Salary Income", value=1200000, step=10000, help="Includes Basic, HRA, LTA, Bonus, etc.")
income_interest = st.sidebar.number_input("Income from Interest", value=10000, step=1000)
income_other = st.sidebar.number_input("Other Income", value=0, step=5000, help="Rental income, Capital Gains, etc.")

gross_income = income_salary + income_interest + income_other

st.sidebar.header("3. Deductions (Old Regime Only)")
deduction_80c = st.sidebar.number_input("Section 80C", value=150000, max_value=150000, help="EPF, PPF, LIC, ELSS, etc. (Max 1.5L)")
deduction_80d = st.sidebar.number_input("Section 80D", value=25000, help="Health Insurance Premium")
deduction_hra = st.sidebar.number_input("HRA Exemption", value=0, help="Calculated Exempt HRA Amount")
deduction_other = st.sidebar.number_input("Other Deductions", value=0, help="Section 24(b) Home Loan Interest, 80E, etc.")

# Only allow deductions if Old Regime is relevant (though we calculate both)
total_deductions_old = deduction_80c + deduction_80d + deduction_hra + deduction_other

# -----------------------------------------------------------------------------
# Main Calculation Logic
# -----------------------------------------------------------------------------

# --- Old Regime Calculation ---
# 1. Standard Deduction (Old)
std_ded_old = STD_DEDUCTION_OLD if income_salary > 0 else 0
# 2. Taxable Income
taxable_income_old = max(0, gross_income - total_deductions_old - std_ded_old)
# 3. Tax Calculation
tax_old = calculate_tax_old_regime(taxable_income_old, age)
# 4. Surcharge
surcharge_old = calculate_surcharge(tax_old, taxable_income_old, "old")
# 5. Cess
cess_old = (tax_old + surcharge_old) * CESS_RATE
# 6. Total
total_tax_old = tax_old + surcharge_old + cess_old

# --- New Regime Calculation ---
# 1. Standard Deduction (New - Increased to 75k)
std_ded_new = STD_DEDUCTION_NEW if income_salary > 0 else 0
# 2. Taxable Income (Most 80C/80D deductions removed)
# Note: NPS contribution by employer (80CCD(2)) is allowed in New Regime, but omitted here for simplicity.
taxable_income_new = max(0, gross_income - std_ded_new)
# 3. Tax Calculation
tax_new = calculate_tax_new_regime(taxable_income_new)
# 4. Surcharge
surcharge_new = calculate_surcharge(tax_new, taxable_income_new, "new")
# 5. Cess
cess_new = (tax_new + surcharge_new) * CESS_RATE
# 6. Total
total_tax_new = tax_new + surcharge_new + cess_new

# -----------------------------------------------------------------------------
# Display Results
# -----------------------------------------------------------------------------

# Difference
diff = total_tax_old - total_tax_new

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("📊 Gross Income")
    st.write(f"₹ {gross_income:,.0f}")

with col2:
    st.subheader("🏛️ Old Regime Tax")
    st.write(f"₹ {total_tax_old:,.0f}")

with col3:
    st.subheader("🆕 New Regime Tax")
    st.write(f"₹ {total_tax_new:,.0f}")

st.divider()

# Recommendation
if diff > 0:
    st.success(f"✅ **Recommendation:** Opt for the **New Tax Regime**. You save **₹ {diff:,.0f}**.")
elif diff < 0:
    st.warning(f"✅ **Recommendation:** Opt for the **Old Tax Regime**. You save **₹ {abs(diff):,.0f}**.")
else:
    st.info("ℹ️ Both regimes result in the same tax liability.")

# Detailed Breakdown
st.subheader("📝 Detailed Breakdown")

data = {
    "Category": [
        "Gross Total Income", 
        "Standard Deduction", 
        "Chapter VI-A / Other Deductions", 
        "**Net Taxable Income**", 
        "Income Tax", 
        "Surcharge", 
        "Health & Education Cess (4%)", 
        "**Total Tax Payable**"
    ],
    "Old Regime (₹)": [
        gross_income,
        std_ded_old,
        total_deductions_old,
        taxable_income_old,
        tax_old,
        surcharge_old,
        cess_old,
        total_tax_old
    ],
    "New Regime (₹)": [
        gross_income,
        std_ded_new,
        0, # Deductions mostly nil
        taxable_income_new,
        tax_new,
        surcharge_new,
        cess_new,
        total_tax_new
    ]
}

df = pd.DataFrame(data)

# Formatting for display
df["Old Regime (₹)"] = df["Old Regime (₹)"].apply(lambda x: f"{x:,.0f}")
df["New Regime (₹)"] = df["New Regime (₹)"].apply(lambda x: f"{x:,.0f}")

st.table(df)

# Visual Comparison
st.subheader("📈 Visual Comparison")
chart_data = pd.DataFrame({
    "Regime": ["Old Regime", "New Regime"],
    "Tax Payable": [total_tax_old, total_tax_new]
})

fig = px.bar(
    chart_data, 
    x="Regime", 
    y="Tax Payable", 
    color="Regime", 
    text="Tax Payable",
    title="Tax Liability Comparison",
    color_discrete_sequence=["#FF6F61", "#6B5B95"]
)
fig.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
st.plotly_chart(fig, use_container_width=True)

st.caption("Disclaimer: This tool is for educational purposes. Please consult a CA or tax professional for official filing.")