from flask import Flask, render_template, request, redirect, session
import sqlite3
import yfinance as yf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

app = Flask(__name__)
app.secret_key = "ai_project_secret"

# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT,
        password TEXT)""")

    cur.execute("""CREATE TABLE IF NOT EXISTS portfolio(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        stock TEXT)""")

    conn.commit()
    conn.close()

init_db()

# ---------- MARKET MOVERS ----------
def get_market_movers():
    stocks = [
        "RELIANCE.NS","TCS.NS","INFY.NS","HDFCBANK.NS","ICICIBANK.NS",
        "SBIN.NS","ITC.NS","LT.NS","WIPRO.NS","TATAMOTORS.NS"
    ]
    data_list=[]
    for s in stocks:
        try:
            t=yf.Ticker(s)
            df=t.history(period="2d")
            if len(df)>=2:
                prev=df['Close'].iloc[-2]
                last=df['Close'].iloc[-1]
                change=((last-prev)/prev)*100
                data_list.append((s.replace(".NS",""),round(change,2)))
        except:
            pass

    gainers=sorted(data_list,key=lambda x:x[1],reverse=True)[:5]
    losers=sorted(data_list,key=lambda x:x[1])[:5]
    return gainers,losers

# ---------- NIFTY ----------
def get_nifty():
    try:
        df=yf.Ticker("^NSEI").history(period="1d")
        if not df.empty:
            return round(float(df['Close'].iloc[-1]),2)
    except:
        pass
    return "Market Closed"

# ---------- WORLD ----------
def get_world_market():
    data={}
    try:
        df=yf.Ticker("^DJI").history(period="1d")
        if not df.empty:
            data["dow"]=round(float(df['Close'].iloc[-1]),2)
    except:
        data["dow"]="NA"

    try:
        df=yf.Ticker("^IXIC").history(period="1d")
        if not df.empty:
            data["nasdaq"]=round(float(df['Close'].iloc[-1]),2)
    except:
        data["nasdaq"]="NA"

    try:
        df=yf.Ticker("BTC-USD").history(period="1d")
        if not df.empty:
            data["btc"]=round(float(df['Close'].iloc[-1]),2)
    except:
        data["btc"]="NA"

    try:
        df=yf.Ticker("GC=F").history(period="1d")
        if not df.empty:
            data["gold"]=round(float(df['Close'].iloc[-1]),2)
    except:
        data["gold"]="NA"

    return data

# ---------- LOGIN ----------
@app.route('/')
def login():
    return render_template("login.html")

# ---------- SIGNUP ----------
@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method=="POST":
        username=request.form['username']
        email=request.form['email']
        password=request.form['password']

        conn=sqlite3.connect("database.db")
        cur=conn.cursor()
        cur.execute("INSERT INTO users(username,email,password) VALUES(?,?,?)",
                    (username,email,password))
        conn.commit()
        conn.close()
        return redirect('/')
    return render_template("signup.html")

# ---------- LOGIN CHECK ----------
@app.route('/home', methods=['POST'])
def home():
    email=request.form['email']
    password=request.form['password']

    conn=sqlite3.connect("database.db")
    cur=conn.cursor()
    cur.execute("SELECT * FROM users WHERE email=? AND password=?",(email,password))
    user=cur.fetchone()
    conn.close()

    if user:
        session['user']=user[1]
        return redirect('/dashboard')
    return "Login Failed"

# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    gainers,losers=get_market_movers()
    nifty_value=get_nifty()
    world=get_world_market()

    return render_template("dashboard.html",
                           user=session['user'],
                           gainers=gainers,
                           losers=losers,
                           nifty=nifty_value,
                           world=world)

# ---------- PREDICT ----------
@app.route('/predict', methods=['POST'])
def predict():
    if 'user' not in session:
        return redirect('/')

    stock=request.form['stock'].strip().upper()

    try:
        us=["AAPL","TSLA","MSFT","GOOG","AMZN","META","NVDA"]
        crypto=["BTC-USD","ETH-USD","DOGE-USD","SOL-USD"]
        index=["^NSEI","^DJI","^IXIC"]

        currency="₹"
        if stock in crypto:
            currency="$"

        if stock not in us and stock not in crypto and stock not in index and ".NS" not in stock:
            stock=stock+".NS"

        ticker=yf.Ticker(stock)
        df=ticker.history(period="3mo")

        if df.empty:
            return "Stock not found"

        last=float(df['Close'].iloc[-1])
        avg=float(df['Close'].mean())
        pred=(last+avg)/2

        if not os.path.exists("static"):
            os.makedirs("static")

        plt.figure(figsize=(6,3))
        plt.plot(df['Close'])
        plt.title(stock)
        plt.tight_layout()
        plt.savefig("static/graph.png")
        plt.close()

        signal="BUY 📈" if pred>last else "SELL 📉"

        return render_template("result.html",
                               stock=stock,
                               price=round(last,2),
                               prediction=round(pred,2),
                               signal=signal,
                               currency=currency)

    except Exception as e:
        return str(e)

# ---------- PORTFOLIO SAVE ----------
@app.route('/save', methods=['POST'])
def save():
    if 'user' not in session:
        return redirect('/')

    stock=request.form['stock']
    conn=sqlite3.connect("database.db")
    cur=conn.cursor()
    cur.execute("INSERT INTO portfolio(username,stock) VALUES(?,?)",
                (session['user'],stock))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

# ---------- PORTFOLIO VIEW ----------
@app.route('/portfolio')
def portfolio():
    if 'user' not in session:
        return redirect('/')

    conn=sqlite3.connect("database.db")
    cur=conn.cursor()
    cur.execute("SELECT stock FROM portfolio WHERE username=?",(session['user'],))
    data=cur.fetchall()
    conn.close()

    return render_template("portfolio.html",stocks=data)

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.pop('user',None)
    return redirect('/')

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)
