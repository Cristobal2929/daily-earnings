# -*- coding: utf-8 -*-
import os
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import Column, Float, Integer, String, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ----------------------------------------------------------------------
# Database setup
# ----------------------------------------------------------------------
DATABASE_URL = "sqlite:///./earnings.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Earnings(Base):
    __tablename__ = "earnings"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(String, nullable=False)
    amount = Column(Float, nullable=False)


# Create tables if they do not exist
Base.metadata.create_all(bind=engine)

# ----------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------
app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    # Retrieve all records and compute total
    db = next(get_db())
    records = db.query(Earnings).order_by(Earnings.date.desc()).all()
    total = sum(r.amount for r in records)

    # Build HTML page
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Daily Earnings Tracker</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin:0; padding:0; background:#f4f4f4; }}
            .container {{ max-width: 800px; margin: auto; padding: 20px; background:#fff; box-shadow:0 0 10px rgba(0,0,0,0.1); }}
            h1 {{ text-align:center; }}
            form {{ display:flex; flex-wrap:wrap; gap:10px; margin-bottom:20px; }}
            input[type="date"], input[type="number"] {{ flex:1 1 200px; padding:8px; border:1px solid #ccc; border-radius:4px; }}
            button {{ padding:10px 20px; background:#28a745; color:#fff; border:none; border-radius:4px; cursor:pointer; }}
            button:hover {{ background:#218838; }}
            table {{ width:100%; border-collapse:collapse; margin-top:20px; }}
            th, td {{ padding:12px; border-bottom:1px solid #ddd; text-align:left; }}
            th {{ background:#f8f8f8; }}
            @media (max-width:600px) {{
                form {{ flex-direction:column; }}
                button {{ width:100%; }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Daily Earnings Tracker</h1>
            <form action="/add" method="post">
                <input type="date" name="date" required>
                <input type="number" name="amount" step="0.01" placeholder="Amount" required>
                <button type="submit">Add</button>
            </form>

            <h2>Entries</h2>
            <table>
                <thead>
                    <tr><th>Date</th><th>Amount</th></tr>
                </thead>
                <tbody>
    """
    for rec in records:
        html_content += f"<tr><td>{rec.date}</td><td>${rec.amount:,.2f}</td></tr>\n"

    html_content += f"""
                </tbody>
            </table>
            <h2>Total Earned: ${total:,.2f}</h2>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/add")
async def add_earning(date: str = Form(...), amount: float = Form(...)):
    db = next(get_db())
    new_entry = Earnings(date=date, amount=amount)
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)
    # Redirect back to the root page
    return RedirectResponse(url="/", status_code=303)


if __name__ == "__main__":
    import os, uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))