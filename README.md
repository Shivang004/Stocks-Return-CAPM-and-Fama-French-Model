# 📈 Predicting Stock Returns using CAPM and Fama-French Model

This project implements **Capital Asset Pricing Model (CAPM)** and the **Fama-French Three-Factor Model** to analyze and predict stock returns. Using historical financial data, we compare both models in terms of accuracy, portfolio optimization, and error reduction.

---

## 🚀 Project Overview

- Implemented **CAPM** to estimate expected returns based on market risk (β), risk-free rate, and market return.  
- Extended analysis with the **Fama-French Three-Factor Model** to account for market, size, and value factors.  
- Performed portfolio optimization using **Sharpe Ratio** and constructed the **Efficient Frontier**.  
- Compared model performances in predicting returns.  

---

## 📂 Repository Structure

```
Stocks-Return-CAPM-and-Fama-French-Model/
│── code.ipynb                  # Main Jupyter Notebook with implementation
│── README.md                   # Project documentation
```

---

## ⚙️ Installation & Requirements

Clone the repository:

```bash
git clone https://github.com/your-username/Stocks-Return-CAPM-and-Fama-French-Model.git
cd Stocks-Return-CAPM-and-Fama-French-Model
```

Install dependencies:

```bash
pip install pandas numpy matplotlib scipy pandas_datareader datetime
```

---

## 📊 Models Implemented

### 1. **Capital Asset Pricing Model (CAPM)**  
- Formula:  
  E(Ri) = Rf + βi (E(Rm) - Rf)  
- Steps:  
  - Import data from **Yahoo Finance**  
  - Compute daily returns  
  - Apply **Linear Regression** to estimate α and β  
  - Plot **Security Market Line (SML)**  
  - Calculate portfolio returns and Sharpe Ratio  

### 2. **Fama-French Three-Factor Model**  
- Formula:  
  Ri - Rf = α + β (Rm - Rf) + s·SMB + h·HML + ε  
- Steps:  
  - Collect Fama-French factors (Market, SMB, HML)  
  - Run regression on excess returns  
  - Compare errors with CAPM predictions  
  - Evaluate model performance using R² and residual analysis  

---

## 📈 Results

- **CAPM Model**: Achieved ~92% prediction accuracy  
- **Fama-French Model**: Achieved ~95% prediction accuracy (improved fit)  
- Efficient Frontier plotted to optimize portfolios with **maximum Sharpe Ratio (~1.9)**  
- Visualizations:  
  - Stock closing values & adjusted returns  
  - Scatter plots of daily returns  
  - Regression lines for α, β  
  - Portfolio risk-return trade-off  

---

## 📌 Key Learnings

- Gained hands-on experience with financial modeling in Python.  
- Understood how **systematic risk (β)** impacts expected returns.  
- Learned how additional factors in **Fama-French** improve explanatory power.  
- Practiced **portfolio optimization** and risk-adjusted performance metrics.  

---

## 🖼️ Presentation

A detailed presentation of the project can be found in:  
📑 `P33_Predicting Stock Return.pptx`  

---

## 👨‍💻 Authors

- **Shivang Agarwal**  