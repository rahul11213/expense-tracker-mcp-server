from fastmcp import FastMCP
import os
import json
import sqlite3

CATEGORY_PATH = os.path.join(os.path.dirname(__file__),'categories.json')
DB_PATH = os.path.join(os.path.dirname(__file__),'expenses.db')

mcp = FastMCP(name='ExpenseTrackerServer')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses(
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   date TEXT NOT NULL,
                   amount REAL NOT NULL,
                   category TEXT COLLATE NOCASE NOT NULL,
                   subcategory TEXT COLLATE NOCASE DEFAULT '',
                   note TEXT DEFAULT ''
                   )'''
        )

init_db()

@mcp.tool
def add_expense(id,date,amount,category='',subcategory='',note=''):
    '''Add new expense entries to the database.'''
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
        '''INSERT INTO expenses
        (id,date,amount,category,subcategory,note) 
        VALUES (?,?,?,?,?,?)''',
        (id,date,amount,category,subcategory,note)
        )
        conn.commit()
    except sqlite3.Error as e:
        return f'Database error: {e}'
    finally:
        conn.close()

@mcp.tool
def list_expense(start_date,end_date):
    '''List expense entries within an inclusive date range.'''
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        query = '''SELECT id,date,amount,category,subcategory,note FROM expenses
                WHERE date BETWEEN ? AND ? ORDER BY id ASC'''
        values = (start_date,end_date)

        cur = cursor.execute(query,values)

        cols = [d[0] for d in cur.description]
        return [dict(zip(cols,r)) for r in cur.fetchall()]
    
    except sqlite3.Error as e:
        return f'Database error: {e}'
    finally:
        conn.close()

@mcp.tool
def summarize(start_date,end_date,category=None):
    '''Summarize expenses by category within an inclusive date range.'''
    try:
        with sqlite3.connect(DB_PATH) as conn:
            query = '''
            SELECT category,SUM(amount) as total_amount FROM expenses
            WHERE date BETWEEN ? AND ?'''
            PARAMS = [start_date,end_date]

            if category:
                query += "AND category = ?"
                PARAMS.append(category)
            query += "GROUP BY category ORDER BY category ASC"

            cur = conn.execute(query,PARAMS)
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols,r)) for r in cur.fetchall()]
        
    except sqlite3.Error as e:
        return f'Database error : {str(e)}'
    
    finally:
        conn.close()


@mcp.resource('expense://categories',mime_type='application/json')
def categories():
    """Return the list of expense categories."""
    with open(CATEGORY_PATH,'r',encoding='utf-8') as f:
        return json.dumps(json.load(f))

if __name__ == '__main__':
    mcp.run(transport='http',host='0.0.0.0',port=8000)
