from mcp.server.fastmcp import FastMCP
from typing import List
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from pymongo.collection import Collection
from dotenv import load_dotenv
import os

load_dotenv()

# MongoDB connection
uri = os.getenv("MONGO_URI")
client = MongoClient(uri, server_api=ServerApi('1'))
db = client['leave_management_db']
employees_collection: Collection = db['EmployeeLeaves']
employee_details_collection: Collection = db['EmployeeDetails']

# Create MCP server
mcp = FastMCP("LeaveManagementServer")

# ➕ Add employee (asks for all details)
@mcp.tool()
def add_employee(employee_id: str, name: str, email: str, department: str, starting_balance: int) -> str:
    """Add a new employee to both collections (personal + leave)"""
    if employee_details_collection.find_one({"employee_id": employee_id}) or employees_collection.find_one({"employee_id": employee_id}):
        return f"Employee {employee_id} already exists."

    # Save personal details
    employee_details_collection.insert_one({
        "employee_id": employee_id,
        "name": name,
        "email": email,
        "department": department
    })

    # Save leave details
    employees_collection.insert_one({
        "employee_id": employee_id,
        "balance": starting_balance,
        "history": []
    })

    return f"Employee {employee_id} added successfully."

# 👤 Show all personal details
@mcp.tool()
def get_all_employee_details() -> str:
    """List all employee personal information"""
    employees = employee_details_collection.find()
    result = [
        f"ID: {emp.get('employee_id')} | Name: {emp.get('name')} | Email: {emp.get('email')} | Dept: {emp.get('department')}"
        for emp in employees
    ]
    return "\n".join(result) if result else "No employee personal data found."

# 📄 Show all leave records
@mcp.tool()
def get_all_employees() -> str:
    """List all employee leave records"""
    employees = employees_collection.find()
    result = []
    for emp in employees:
        emp_id = emp.get("employee_id", "Unknown")
        balance = emp.get("balance", "N/A")
        history = emp.get("history", [])
        history_str = ', '.join(history) if history else "No leave taken"
        result.append(f"ID: {emp_id}, Balance: {balance}, History: {history_str}")
    return "\n".join(result) if result else "No leave records found."

@mcp.tool()
def delete_employee(employee_id: str) -> str:
    """Delete an employee's personal and leave records"""
    details_result = employee_details_collection.delete_one({"employee_id": employee_id})
    leave_result = employees_collection.delete_one({"employee_id": employee_id})

    if details_result.deleted_count > 0 or leave_result.deleted_count > 0:
        return f"Employee {employee_id} deleted from system."
    else:
        return f"No employee found with ID {employee_id}."


# 🔍 Get leave balance
@mcp.tool()
def get_leave_balance(employee_id: str) -> str:
    """Check available leave balance"""
    employee = employees_collection.find_one({"employee_id": employee_id})
    if employee:
        return f"{employee_id} has {employee['balance']} leave days remaining."
    return "Employee ID not found."

# 📆 Apply for leave
@mcp.tool()
def apply_leave(employee_id: str, leave_dates: List[str]) -> str:
    """Apply leave for the specified dates"""
    employee = employees_collection.find_one({"employee_id": employee_id})
    if not employee:
        return "Employee ID not found."

    requested_days = len(leave_dates)
    available_balance = employee.get("balance", 0)

    if available_balance < requested_days:
        return f"Insufficient leave balance. You requested {requested_days} day(s) but have only {available_balance}."

    new_balance = available_balance - requested_days
    update_result = employees_collection.update_one(
        {"employee_id": employee_id},
        {"$set": {"balance": new_balance}, "$push": {"history": {"$each": leave_dates}}}
    )

    if update_result.modified_count > 0:
        return f"Leave applied for {requested_days} day(s). Remaining balance: {new_balance}."
    else:
        return "Failed to apply leave. Please try again."
# 📜 Get leave history
@mcp.tool()
def get_leave_history(employee_id: str) -> str:
    """Get list of leave dates taken"""
    employee = employees_collection.find_one({"employee_id": employee_id})
    if employee:
        history = employee.get('history', [])
        history_str = ', '.join(history) if history else "No leaves taken."
        return f"Leave history for {employee_id}: {history_str}"
    return "Employee ID not found."

# 🙋 Greeting
@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    return f"Hello, {name}! How can I assist you with leave management today?"

# Test MongoDB connection
def connect_to_mongo_db():
    try:
        client.admin.command('ping')
        print("Connected to MongoDB successfully.")
    except Exception as e:
        print("MongoDB connection error:", e)

# Run server
if __name__ == "__main__":
    connect_to_mongo_db()
    mcp.run()
