# 📊 Options Flow Tracker

A sleek, local-first application to track and analyze daily options flow data. Upload your nightly options data exports and build a historical database for analysis.

![Dashboard Preview](https://via.placeholder.com/800x400/1a1a2e/6366f1?text=Options+Flow+Tracker)

## ✨ Features

- **📤 Easy Upload**: Drag-and-drop Excel/CSV files
- **📅 Date Management**: Automatically tracks data by date, handles duplicates
- **🔍 Powerful Filtering**: Filter by date range, symbol, score, flag type
- **📈 Dashboard**: Quick stats and top picks at a glance
- **📥 Export**: Download filtered data as Excel or CSV
- **🗄️ SQLite Backend**: Handles 100K-200K+ records efficiently
- **🎨 Dark Theme**: Easy on the eyes for late-night analysis

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Download/Clone** this folder to your local machine

2. **Run the start script**:

   **On Mac/Linux:**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```

   **On Windows:**
   ```
   Double-click start.bat
   ```

3. **Open your browser** to http://localhost:3000

That's it! The application will:
- Install required Python packages automatically
- Start the API server on port 8000
- Start the frontend on port 3000
- Create the SQLite database automatically

## 📁 Project Structure

```
options-tracker/
├── backend/
│   ├── app.py              # FastAPI server
│   ├── requirements.txt    # Python dependencies
│   └── options_data.db     # SQLite database (auto-created)
├── frontend/
│   └── index.html          # React frontend (single file)
├── start.sh                # Mac/Linux startup script
├── start.bat               # Windows startup script
└── README.md               # This file
```

## 📊 Data Format

The application expects Excel or CSV files with these columns (matching your sample):

| Column | Description |
|--------|-------------|
| Symbol | Stock ticker |
| % Change from Open | Daily price change |
| IV30 Change | IV change |
| Call Premium / Put Premium | Options premiums |
| Cumulative Call/Put Delta/Gamma | Greeks |
| Call Volume / Put Volume | Volume data |
| Final_Score | Composite score |
| Flag | Classification (Directional, etc.) |
| Rank | Daily ranking |
| ... and more |

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/upload` | POST | Upload new data file |
| `/data` | GET | Query data with filters |
| `/dates` | GET | List all available dates |
| `/symbols` | GET | List all symbols |
| `/stats` | GET | Get dashboard statistics |
| `/export` | GET | Export filtered data |
| `/data/{date}` | DELETE | Delete data for a date |
| `/symbol/{symbol}/history` | GET | Get symbol history |

### Interactive API Docs

Visit http://localhost:8000/docs for Swagger UI documentation.

## 💡 Usage Tips

### Daily Workflow

1. Export your options data from Google Sheets as Excel/CSV
2. Open the tracker and go to "Upload" tab
3. Select the date (defaults to today)
4. Drag & drop your file
5. Data is automatically integrated!

### Duplicate Handling

If you upload data for a date that already exists, the old data is **replaced** with the new data. This prevents duplicates and lets you re-upload corrected data.

### Filtering Data

- Use date range filters to compare across days
- Search by symbol to track specific stocks
- Set minimum score threshold to filter noise
- Filter by flag type (Directional, Hedging, etc.)

### Exporting Data

Click "Export Excel" or "Export CSV" to download filtered data. The export respects your current filter settings.

## 🛠️ Manual Setup (Alternative)

If the start scripts don't work, you can start manually:

```bash
# Terminal 1 - Backend
cd backend
pip install -r requirements.txt
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 - Frontend
cd frontend
python -m http.server 3000
```

## 📦 Dependencies

**Backend (Python):**
- FastAPI - Modern web framework
- uvicorn - ASGI server
- pandas - Data manipulation
- openpyxl - Excel file support
- python-multipart - File upload support

**Frontend:**
- React 18 (via CDN)
- Tailwind CSS (via CDN)

## 🗄️ Database

The SQLite database (`options_data.db`) is created automatically in the `backend/` folder.

**To backup your data:**
Simply copy the `options_data.db` file.

**To reset:**
Delete `options_data.db` and restart the server.

## 🔮 Future Enhancements

Ideas for future versions:
- [ ] Charts and visualizations
- [ ] Symbol watchlists
- [ ] Alerts/notifications
- [ ] Google Sheets direct integration
- [ ] Automated daily imports
- [ ] Multi-user support with auth

## 🐛 Troubleshooting

**Port already in use:**
```bash
# Find and kill process on port 8000
lsof -i :8000
kill -9 <PID>
```

**Module not found errors:**
```bash
pip install -r backend/requirements.txt --break-system-packages
```

**CORS errors:**
Make sure you're accessing via http://localhost:3000, not by opening the HTML file directly.

---

Built with ❤️ for options traders
