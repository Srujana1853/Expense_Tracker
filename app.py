from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
from datetime import date
import plotly.express as px
import pandas as pd
import json
import os

app = Flask(__name__)
app.secret_key = "srujana123"

def get_db():
    conn = sqlite3.connect('expenses.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL,
        password TEXT NOT NULL
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS expenses (
        expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        description TEXT,
        date TEXT NOT NULL
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS categories (
        category_id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT NOT NULL
    )''')
    categories = ['Food','Travel','Shopping','Education',
                  'Health','Entertainment','Rent','Others']
    for cat in categories:
        cur.execute("INSERT OR IGNORE INTO categories (category_name) VALUES (?)", (cat,))
    conn.commit()
    conn.close()

@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username, email, password) VALUES (?,?,?)",
                    (username, email, password))
        conn.commit()
        conn.close()
        flash('Account created! Please login!', 'success')
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?",
                    (email, password))
        user = cur.fetchone()
        conn.close()
        if user:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            flash(f'Welcome back {user["username"]}!', 'success')
            return redirect('/dashboard')
        else:
            flash('Wrong email or password!', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect('/login')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT SUM(amount) FROM expenses WHERE user_id=?",
                (session['user_id'],))
    total = cur.fetchone()[0] or 0

    cur.execute("SELECT SUM(amount) FROM expenses WHERE user_id=? AND strftime('%m', date)=strftime('%m', 'now')",
                (session['user_id'],))
    monthly = cur.fetchone()[0] or 0

    cur.execute("SELECT COUNT(*) FROM expenses WHERE user_id=?",
                (session['user_id'],))
    count = cur.fetchone()[0] or 0

    cur.execute("SELECT category, SUM(amount) as total FROM expenses WHERE user_id=? GROUP BY category",
                (session['user_id'],))
    chart_data = cur.fetchall()

    cur.execute("SELECT strftime('%m', date) as month, SUM(amount) as total FROM expenses WHERE user_id=? GROUP BY month ORDER BY month",
                (session['user_id'],))
    monthly_data = cur.fetchall()
    conn.close()

    pie_chart = None
    bar_chart = None
    top_category = "N/A"

    if chart_data:
        df = pd.DataFrame(chart_data, columns=['category', 'total'])
        fig = px.pie(df, values='total', names='category',
                    title='Spending by Category',
                    color_discrete_sequence=px.colors.sequential.Blues_r)
        pie_chart = fig.to_html(full_html=False)
        top_category = df.loc[df['total'].idxmax(), 'category']

    if monthly_data:
        months = ['Jan','Feb','Mar','Apr','May','Jun',
                 'Jul','Aug','Sep','Oct','Nov','Dec']
        df2 = pd.DataFrame(monthly_data, columns=['month', 'total'])
        df2['month'] = df2['month'].apply(lambda x: months[int(x)-1])
        fig2 = px.bar(df2, x='month', y='total',
                     title='Monthly Spending',
                     color='total',
                     color_continuous_scale='Blues')
        bar_chart = fig2.to_html(full_html=False)

    return render_template('dashboard.html',
                         total=round(total, 2),
                         monthly=round(monthly, 2),
                         count=count,
                         pie_chart=pie_chart,
                         bar_chart=bar_chart,
                         top_category=top_category)

@app.route('/add', methods=['GET', 'POST'])
def add_expense():
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    if request.method == 'POST':
        category = request.form['category']
        amount = request.form['amount']
        description = request.form['description']
        expense_date = request.form['date']
        cur.execute("INSERT INTO expenses (user_id, category, amount, description, date) VALUES (?,?,?,?,?)",
                    (session['user_id'], category, amount, description, expense_date))
        conn.commit()
        conn.close()
        flash('Expense added successfully!', 'success')
        return redirect('/dashboard')
    cur.execute("SELECT * FROM categories")
    categories = cur.fetchall()
    conn.close()
    return render_template('add_expense.html', categories=categories)

@app.route('/view')
def view_expenses():
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC",
                (session['user_id'],))
    expenses = cur.fetchall()
    conn.close()
    return render_template('view_expense.html', expenses=expenses)

@app.route('/delete/<int:expense_id>')
def delete_expense(expense_id):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE expense_id=? AND user_id=?",
                (expense_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Expense deleted!', 'success')
    return redirect('/view')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)