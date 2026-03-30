from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import sqlite3
import pandas as pd
import io
from datetime import datetime, date
from typing import Optional
import json

app = FastAPI(title="Options Flow Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "options_data.db"

SCAN_TYPES = [
    {"id": "newly_opened", "name": "Newly Opened", "color": "#10b981"},
    {"id": "lotto", "name": "LOTTO", "color": "#f59e0b"},
    {"id": "index_next_day", "name": "Index Next Day", "color": "#6366f1"},
    {"id": "market_cap", "name": "Market CAP", "color": "#ec4899"},
    {"id": "sigma_pct_change", "name": "Sigma % Change", "color": "#8b5cf6"},
    {"id": "put_premium", "name": "PUT Premium", "color": "#ef4444"},
    {"id": "index_call_premium", "name": "Index Call Premium", "color": "#06b6d4"},
    {"id": "chatgpt", "name": "ChatGPT", "color": "#84cc16"},
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    # Flexible schema - stores data as JSON for different scan types
    conn.execute("""
        CREATE TABLE IF NOT EXISTS options_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_type TEXT NOT NULL,
            upload_date TEXT NOT NULL,
            symbol TEXT NOT NULL,
            data JSON NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_scan_type ON options_data(scan_type)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_upload_date ON options_data(upload_date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_symbol ON options_data(symbol)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_scan_date ON options_data(scan_type, upload_date)")
    conn.commit()
    conn.close()

init_db()

# Common column name normalization
def normalize_columns(df):
    column_map = {
        '% Change from Open': 'pct_change_open',
        '% Change from Close': 'pct_change_close',
        'Call Premium': 'call_premium',
        'Put Premium': 'put_premium',
        'Call Volume': 'call_volume',
        'Put Volume': 'put_volume',
        'Volume': 'volume',
        'Average Volume': 'avg_volume',
        'IV30': 'iv30',
        'IV30 Percentage Change': 'iv30_pct_change',
        'IV30 5-Day Change': 'iv30_5day_change',
        'Cumulative Call Delta': 'call_delta',
        'Cumulative Put Delta': 'put_delta',
        'Cumulative Call Gamma': 'call_gamma',
        'Cumulative Put Gamma': 'put_gamma',
        'Cumulative Call Vega': 'call_vega',
        'Cumulative Put Vega': 'put_vega',
        'Call Put Ratio': 'call_put_ratio',
        'Sigma 1 Sigma 2 Ratio': 'sigma_ratio',
        'Sigma 1 Percentage Change': 'sigma1_pct_change',
        'Sigma 2 Percentage Change': 'sigma2_pct_change',
        'Sigma 1': 'sigma1',
        'Sigma 2': 'sigma2',
        'Sigma 1 vs. Sigma 2': 'sigma1_vs_sigma2',
        'Call Open Interest 1-Day Change Percent': 'call_oi_change',
        'Put Open Interest 1-Day Change Percent': 'put_oi_change',
        'Total Open Interest 1-Day Change Percent': 'total_oi_change',
        'Market Capitalization': 'market_cap',
        'Option Volume': 'option_volume',
        'Average Call Volume': 'avg_call_volume',
        'Call Trade Count': 'call_trade_count',
        'Call Volume 1 Day Ago': 'call_vol_1d_ago',
        'Put Volume 1 Day Ago': 'put_vol_1d_ago',
        'Last': 'last_price',
        'Symbol': 'symbol',
    }
    df = df.rename(columns=column_map)
    return df

@app.get("/")
def root():
    return {"status": "Options Flow Tracker API is running"}

@app.get("/scan-types")
def get_scan_types():
    return {"scan_types": SCAN_TYPES}

@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...), 
    upload_date: Optional[str] = None,
    scan_type: str = "newly_opened"
):
    if not file.filename.endswith(('.xlsx', '.xls', '.csv')):
        raise HTTPException(400, "Only Excel or CSV files are supported")
    
    valid_scan_types = [s["id"] for s in SCAN_TYPES]
    if scan_type not in valid_scan_types:
        raise HTTPException(400, f"Invalid scan type")
    
    try:
        contents = await file.read()
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
        
        # Normalize column names
        df = normalize_columns(df)
        
        if 'symbol' not in df.columns:
            raise HTTPException(400, "File must have a Symbol column")
        
        # Clean symbol column (remove quotes)
        df['symbol'] = df['symbol'].astype(str).str.strip().str.strip('"')
        
        date_val = upload_date if upload_date else date.today().isoformat()
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Check existing and delete if same scan_type + date
        cursor.execute(
            "SELECT COUNT(*) FROM options_data WHERE upload_date = ? AND scan_type = ?", 
            (date_val, scan_type)
        )
        existing = cursor.fetchone()[0]
        
        scan_name = next((s["name"] for s in SCAN_TYPES if s["id"] == scan_type), scan_type)
        
        if existing > 0:
            cursor.execute(
                "DELETE FROM options_data WHERE upload_date = ? AND scan_type = ?", 
                (date_val, scan_type)
            )
            message = f"Replaced {existing} '{scan_name}' records for {date_val}"
        else:
            message = f"Added {len(df)} '{scan_name}' records for {date_val}"
        
        # Insert each row
        for _, row in df.iterrows():
            symbol = row['symbol']
            # Convert row to dict, excluding symbol
            data_dict = row.drop('symbol').to_dict()
            # Convert NaN to None
            data_dict = {k: (None if pd.isna(v) else v) for k, v in data_dict.items()}
            
            cursor.execute(
                "INSERT INTO options_data (scan_type, upload_date, symbol, data) VALUES (?, ?, ?, ?)",
                (scan_type, date_val, symbol, json.dumps(data_dict))
            )
        
        conn.commit()
        conn.close()
        
        return {
            "status": "success",
            "message": message,
            "rows_inserted": len(df),
            "date": date_val,
            "scan_type": scan_type,
            "scan_name": scan_name,
            "columns_found": list(df.columns)
        }
    except Exception as e:
        raise HTTPException(500, f"Error: {str(e)}")

@app.get("/data")
def get_data(
    scan_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    symbol: Optional[str] = None,
    limit: int = Query(default=1000, le=10000),
    offset: int = 0
):
    conn = get_db()
    query = "SELECT * FROM options_data WHERE 1=1"
    params = []
    
    if scan_type:
        query += " AND scan_type = ?"
        params.append(scan_type)
    if start_date:
        query += " AND upload_date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND upload_date <= ?"
        params.append(end_date)
    if symbol:
        query += " AND symbol LIKE ?"
        params.append(f"%{symbol.upper()}%")
    
    query += " ORDER BY upload_date DESC, symbol ASC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor = conn.execute(query, params)
    rows = []
    for row in cursor.fetchall():
        item = dict(row)
        # Parse JSON data and merge
        data = json.loads(item.pop('data'))
        item.update(data)
        rows.append(item)
    
    # Count
    count_query = "SELECT COUNT(*) FROM options_data WHERE 1=1"
    count_params = []
    if scan_type:
        count_query += " AND scan_type = ?"
        count_params.append(scan_type)
    if start_date:
        count_query += " AND upload_date >= ?"
        count_params.append(start_date)
    if end_date:
        count_query += " AND upload_date <= ?"
        count_params.append(end_date)
    if symbol:
        count_query += " AND symbol LIKE ?"
        count_params.append(f"%{symbol.upper()}%")
    
    total = conn.execute(count_query, count_params).fetchone()[0]
    conn.close()
    
    return {"data": rows, "total": total}

@app.get("/dates")
def get_available_dates(scan_type: Optional[str] = None):
    conn = get_db()
    if scan_type:
        cursor = conn.execute("""
            SELECT upload_date, COUNT(*) as count 
            FROM options_data 
            WHERE scan_type = ?
            GROUP BY upload_date 
            ORDER BY upload_date DESC
        """, (scan_type,))
    else:
        cursor = conn.execute("""
            SELECT upload_date, COUNT(*) as count 
            FROM options_data 
            GROUP BY upload_date 
            ORDER BY upload_date DESC
        """)
    dates = [{"date": row[0], "count": row[1]} for row in cursor.fetchall()]
    conn.close()
    return {"dates": dates}

@app.get("/symbols")
def get_symbols(scan_type: Optional[str] = None):
    conn = get_db()
    if scan_type:
        cursor = conn.execute(
            "SELECT DISTINCT symbol FROM options_data WHERE scan_type = ? ORDER BY symbol",
            (scan_type,)
        )
    else:
        cursor = conn.execute("SELECT DISTINCT symbol FROM options_data ORDER BY symbol")
    symbols = [row[0] for row in cursor.fetchall()]
    conn.close()
    return {"symbols": symbols}

@app.get("/stats")
def get_stats(scan_type: Optional[str] = None):
    conn = get_db()
    stats = {}
    
    if scan_type:
        stats['total_records'] = conn.execute(
            "SELECT COUNT(*) FROM options_data WHERE scan_type = ?", (scan_type,)
        ).fetchone()[0]
        stats['total_dates'] = conn.execute(
            "SELECT COUNT(DISTINCT upload_date) FROM options_data WHERE scan_type = ?", (scan_type,)
        ).fetchone()[0]
        stats['total_symbols'] = conn.execute(
            "SELECT COUNT(DISTINCT symbol) FROM options_data WHERE scan_type = ?", (scan_type,)
        ).fetchone()[0]
        latest = conn.execute(
            "SELECT MAX(upload_date) FROM options_data WHERE scan_type = ?", (scan_type,)
        ).fetchone()[0]
        stats['latest_date'] = latest
        
        if latest:
            cursor = conn.execute("""
                SELECT symbol, data FROM options_data 
                WHERE upload_date = ? AND scan_type = ?
                LIMIT 5
            """, (latest, scan_type))
            top = []
            for row in cursor.fetchall():
                data = json.loads(row[1])
                top.append({"symbol": row[0], **data})
            stats['top_today'] = top
    else:
        stats['total_records'] = conn.execute("SELECT COUNT(*) FROM options_data").fetchone()[0]
        stats['total_dates'] = conn.execute("SELECT COUNT(DISTINCT upload_date) FROM options_data").fetchone()[0]
        stats['total_symbols'] = conn.execute("SELECT COUNT(DISTINCT symbol) FROM options_data").fetchone()[0]
        latest = conn.execute("SELECT MAX(upload_date) FROM options_data").fetchone()[0]
        stats['latest_date'] = latest
        
        if latest:
            cursor = conn.execute("""
                SELECT symbol, scan_type, data FROM options_data 
                WHERE upload_date = ?
                LIMIT 5
            """, (latest,))
            top = []
            for row in cursor.fetchall():
                data = json.loads(row[2])
                top.append({"symbol": row[0], "scan_type": row[1], **data})
            stats['top_today'] = top
    
    # Get counts per scan type
    type_counts = conn.execute("""
        SELECT scan_type, COUNT(*) as count 
        FROM options_data 
        GROUP BY scan_type
    """).fetchall()
    stats['scan_type_counts'] = {row[0]: row[1] for row in type_counts}
    
    conn.close()
    return stats

@app.get("/columns")
def get_columns(scan_type: str):
    """Get available columns for a scan type"""
    conn = get_db()
    cursor = conn.execute(
        "SELECT data FROM options_data WHERE scan_type = ? LIMIT 1",
        (scan_type,)
    )
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = json.loads(row[0])
        return {"columns": list(data.keys())}
    return {"columns": []}

@app.get("/export")
def export_data(
    scan_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    format: str = "xlsx"
):
    conn = get_db()
    query = "SELECT * FROM options_data WHERE 1=1"
    params = []
    
    if scan_type:
        query += " AND scan_type = ?"
        params.append(scan_type)
    if start_date:
        query += " AND upload_date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND upload_date <= ?"
        params.append(end_date)
    
    query += " ORDER BY upload_date DESC, symbol ASC"
    
    cursor = conn.execute(query, params)
    rows = []
    for row in cursor.fetchall():
        item = {'id': row[0], 'scan_type': row[1], 'upload_date': row[2], 'symbol': row[3]}
        data = json.loads(row[4])
        item.update(data)
        rows.append(item)
    conn.close()
    
    df = pd.DataFrame(rows)
    
    output = io.BytesIO()
    if format == "csv":
        df.to_csv(output, index=False)
        media_type = "text/csv"
        filename = f"export_{scan_type or 'all'}.csv"
    else:
        df.to_excel(output, index=False, engine='openpyxl')
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"export_{scan_type or 'all'}.xlsx"
    
    output.seek(0)
    return StreamingResponse(
        output,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.delete("/data/{scan_type}/{date}")
def delete_date(scan_type: str, date: str):
    conn = get_db()
    cursor = conn.execute(
        "DELETE FROM options_data WHERE scan_type = ? AND upload_date = ?", 
        (scan_type, date)
    )
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return {"status": "success", "deleted": deleted}

@app.get("/symbol/{symbol}/history")
def get_symbol_history(symbol: str, scan_type: Optional[str] = None, days: int = 90):
    conn = get_db()
    if scan_type:
        cursor = conn.execute("""
            SELECT upload_date, scan_type, data FROM options_data 
            WHERE symbol = ? AND scan_type = ?
            ORDER BY upload_date ASC LIMIT ?
        """, (symbol.upper(), scan_type, days))
    else:
        cursor = conn.execute("""
            SELECT upload_date, scan_type, data FROM options_data 
            WHERE symbol = ?
            ORDER BY upload_date ASC LIMIT ?
        """, (symbol.upper(), days))
    
    history = []
    for row in cursor.fetchall():
        data = json.loads(row[2])
        history.append({"upload_date": row[0], "scan_type": row[1], **data})
    conn.close()
    return {"symbol": symbol.upper(), "history": history}

@app.get("/symbols/search")
def search_symbols(q: str, limit: int = 20):
    conn = get_db()
    cursor = conn.execute("""
        SELECT DISTINCT symbol FROM options_data 
        WHERE symbol LIKE ? 
        ORDER BY symbol LIMIT ?
    """, (f"%{q.upper()}%", limit))
    symbols = [row[0] for row in cursor.fetchall()]
    conn.close()
    return {"symbols": symbols}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
