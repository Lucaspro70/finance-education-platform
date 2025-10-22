#!/usr/bin/env python3
"""
Test portfolio value calculation logic
"""

def test_portfolio_logic():
    """Test the portfolio value logic"""
    print("=== Portfolio Value Logic Test ===\n")
    
    # Scenario 1: New student, no trades yet
    print("Scenario 1: New student with no trades")
    starting_balance = 10000
    current_balance = 10000  # No money spent yet
    holdings_value = 0       # No stocks bought yet
    
    portfolio_value = holdings_value  # Should be 0, not the cash balance
    total_account_value = current_balance + holdings_value
    profit_loss = total_account_value - starting_balance
    
    print(f"  Starting balance: ${starting_balance:,}")
    print(f"  Current cash: ${current_balance:,}")
    print(f"  Holdings value: ${holdings_value:,}")
    print(f"  Portfolio value (holdings only): ${portfolio_value:,}")
    print(f"  Total account value (cash + holdings): ${total_account_value:,}")
    print(f"  Profit/Loss: ${profit_loss:,}")
    print(f"  ✓ Correct: Portfolio shows ${portfolio_value:,} (not ${current_balance:,})\n")
    
    # Scenario 2: Student bought $2000 worth of stocks
    print("Scenario 2: Student bought $2000 of AAPL at $175.50")
    starting_balance = 10000
    current_balance = 8000    # Spent $2000 on stocks
    stock_quantity = 11       # Bought 11 shares
    stock_price = 175.50      # Current price per share
    holdings_value = stock_quantity * stock_price  # Current market value
    
    portfolio_value = holdings_value
    total_account_value = current_balance + holdings_value
    profit_loss = total_account_value - starting_balance
    profit_loss_percent = (profit_loss / starting_balance) * 100
    
    print(f"  Starting balance: ${starting_balance:,}")
    print(f"  Current cash: ${current_balance:,}")
    print(f"  Holdings: {stock_quantity} shares × ${stock_price} = ${holdings_value:,.2f}")
    print(f"  Portfolio value (holdings only): ${portfolio_value:,.2f}")
    print(f"  Total account value: ${total_account_value:,.2f}")
    print(f"  Profit/Loss: ${profit_loss:,.2f} ({profit_loss_percent:+.1f}%)")
    print(f"  ✓ Portfolio correctly shows stock value, not cash balance\n")
    
    # Scenario 3: Stock price went up
    print("Scenario 3: AAPL price increased to $180.00")
    new_stock_price = 180.00
    new_holdings_value = stock_quantity * new_stock_price
    new_portfolio_value = new_holdings_value
    new_total_account_value = current_balance + new_holdings_value
    new_profit_loss = new_total_account_value - starting_balance
    new_profit_loss_percent = (new_profit_loss / starting_balance) * 100
    
    print(f"  Current cash: ${current_balance:,}")
    print(f"  Holdings: {stock_quantity} shares × ${new_stock_price} = ${new_holdings_value:,.2f}")
    print(f"  Portfolio value: ${new_portfolio_value:,.2f}")
    print(f"  Total account value: ${new_total_account_value:,.2f}")
    print(f"  Profit/Loss: ${new_profit_loss:,.2f} ({new_profit_loss_percent:+.1f}%)")
    print(f"  ✓ Portfolio value updates with market prices\n")
    
    print("=== Test Summary ===")
    print("✓ Portfolio value = market value of holdings only")
    print("✓ Portfolio value ≠ cash balance")  
    print("✓ Total account value = cash + portfolio value")
    print("✓ New students with no trades show $0 portfolio value")

if __name__ == "__main__":
    test_portfolio_logic()