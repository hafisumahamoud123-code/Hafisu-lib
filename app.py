import streamlit as st
import json
import bcrypt
import re
import requests
import random
from pathlib import Path

st.set_page_config(
    page_title="📚 Hafisu's Digital Library",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== ORANGE THEME CSS ==========
st.markdown("""
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=yes">
    <style>
        .stApp { background: linear-gradient(135deg, #ff7e05 0%, #ffb347 100%); }
        .main .block-container { background: rgba(0,0,0,0.05); border-radius: 30px; padding: 2rem 1.5rem !important; max-width: 1200px !important; margin: 1rem auto !important; }
        .book-card { background: rgba(255,255,255,0.95); border-radius: 20px; padding: 1rem; margin-bottom: 1rem; box-shadow: 0 8px 20px rgba(0,0,0,0.1); }
        .stButton > button { background: linear-gradient(90deg, #ff7e05, #ff9f2e); color: white; border: none; border-radius: 30px; padding: 0.5rem 1rem; font-weight: 600; width: 100%; }
        h1, h2, h3 { color: white !important; text-shadow: 2px 2px 4px rgba(0,0,0,0.2); }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #4a2a00, #1f1400); }
        section[data-testid="stSidebar"] * { color: #ffe0b3; }
        .footer { text-align: center; margin-top: 2rem; padding-top: 1rem; border-top: 1px solid rgba(255,255,255,0.3); color: rgba(255,255,255,0.9); font-size: 0.8rem; }
        .creator-badge { text-align: center; font-size: 1rem; font-weight: bold; color: #fff3c9; margin-bottom: 1rem; }
        pre { background: #f4f4f4; padding: 1rem; border-radius: 15px; overflow-x: auto; white-space: pre-wrap; font-family: monospace; max-height: 600px; }
        .announcement-card { background: rgba(255,255,255,0.95); border-left: 10px solid #ff7e05; border-radius: 20px; padding: 1.5rem; margin: 1rem 0; }
    </style>
    <div class="creator-badge">✨ Created by <strong>Hafisu Mahamoud</strong> – University of Ghana, BSc Agriculture ✨</div>
""", unsafe_allow_html=True)

# ========== USER MANAGEMENT ==========
USER_FILE = Path("users.json")

def load_users():
    if USER_FILE.exists():
        with open(USER_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USER_FILE, "w") as f:
        json.dump(users, f, indent=4)

def hash_password(pw):
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

def verify_password(pw, hashed):
    return bcrypt.checkpw(pw.encode(), hashed.encode())

def register_user(username, name, email, password):
    users = load_users()
    if username in users:
        return False, "Username already exists."
    users[username] = {
        "username": username,
        "name": name,
        "email": email,
        "password": hash_password(password),
        "favorites": [],
        "reading_progress": {},
        "challenge": {"goal": 0, "completed": 0}
    }
    save_users(users)
    return True, "Registration successful! Please log in."

def login_user(username, password):
    users = load_users()
    if username not in users:
        return False, "User not found.", None
    if verify_password(password, users[username]["password"]):
        return True, users[username]["name"], users[username]
    return False, "Wrong password.", None

# ========== SESSION STATE ==========
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'current_username' not in st.session_state:
    st.session_state.current_username = ""
if 'current_name' not in st.session_state:
    st.session_state.current_name = ""
if 'user_data' not in st.session_state:
    st.session_state.user_data = None
if 'search_results' not in st.session_state:
    st.session_state.search_results = []
if 'selected_book' not in st.session_state:
    st.session_state.selected_book = None

# ========== API FUNCTIONS ==========
@st.cache_data(ttl=3600)
def search_books(query, subject=None, limit=40):
    url = f"https://gutendex.com/books?search={query}&limit={limit}"
    if subject and subject != "All":
        url += f"&topic={subject.lower().replace(' ', '-')}"
    try:
        response = requests.get(url)
        data = response.json()
        books = data.get("results", [])
        results = []
        for book in books:
            authors = ", ".join([a["name"] for a in book.get("authors", [])]) if book.get("authors") else "Unknown"
            formats = book.get("formats", {})
            cover = formats.get("image/jpeg", "")
            text_link = formats.get("text/html") or formats.get("text/plain; charset=utf-8") or formats.get("application/pdf") or ""
            if text_link and not text_link.startswith("http"):
                text_link = "https:" + text_link if text_link.startswith("//") else text_link
            if not text_link:
                continue
            results.append({
                "id": book["id"],
                "title": book["title"],
                "authors": authors,
                "cover": cover,
                "text_link": text_link,
                "subjects": ", ".join(book.get("subjects", [])[:3])
            })
        return results
    except:
        return []

@st.cache_data(ttl=7200)
def get_random_books(limit=12):
    url = f"https://gutendex.com/books?sort=popular&limit={limit}"
    try:
        response = requests.get(url)
        data = response.json()
        books = data.get("results", [])
        results = []
        for book in books:
            authors = ", ".join([a["name"] for a in book.get("authors", [])]) if book.get("authors") else "Unknown"
            formats = book.get("formats", {})
            cover = formats.get("image/jpeg", "")
            text_link = formats.get("text/html") or formats.get("text/plain; charset=utf-8") or ""
            if text_link and not text_link.startswith("http"):
                text_link = "https:" + text_link if text_link.startswith("//") else text_link
            if not text_link:
                continue
            results.append({
                "id": book["id"],
                "title": book["title"],
                "authors": authors,
                "cover": cover,
                "text_link": text_link,
                "subjects": ", ".join(book.get("subjects", [])[:3])
            })
        return results
    except:
        return []

def fetch_plain_text(url):
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.text
    except:
        pass
    return None

def update_user_field(username, field, value):
    users = load_users()
    if username in users:
        users[username][field] = value
        save_users(users)
        if st.session_state.current_username == username:
            st.session_state.user_data[field] = value
        return True
    return False

# ========== LOGIN / REGISTRATION ==========
if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align: center;'>📚 Hafisu's Digital Library</h1>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        with st.form("login_form"):
            login_user_input = st.text_input("Username", key="login_username")
            login_pass = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Login")
            if submitted:
                ok, name, user_data = login_user(login_user_input, login_pass)
                if ok:
                    st.session_state.logged_in = True
                    st.session_state.current_username = login_user_input
                    st.session_state.current_name = name
                    st.session_state.user_data = user_data
                    st.rerun()
                else:
                    st.error("Invalid username or password")
    
    with tab2:
        with st.form("register_form"):
            new_user = st.text_input("Username", key="reg_username")
            new_name = st.text_input("Full name", key="reg_name")
            new_email = st.text_input("Email", key="reg_email")
            new_pass = st.text_input("Password", type="password", key="reg_password")
            confirm_pass = st.text_input("Confirm password", type="password", key="reg_confirm")
            submitted_reg = st.form_submit_button("Register")
            if submitted_reg:
                if not all([new_user, new_name, new_email, new_pass]):
                    st.error("All fields required.")
                elif new_pass != confirm_pass:
                    st.error("Passwords don't match.")
                elif not re.match(r"[^@]+@[^@]+\.[^@]+", new_email):
                    st.error("Invalid email.")
                else:
                    ok, msg = register_user(new_user, new_name, new_email, new_pass)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

# ========== MAIN LIBRARY ==========
else:
    st.sidebar.image("https://img.icons8.com/fluency/96/books.png", width=80)
    st.sidebar.title("📚 Digital Library")
    st.sidebar.write(f"Welcome, **{st.session_state.current_name}**")
    
    menu = st.sidebar.radio("Navigation", [
        "🔍 Search Books",
        "⭐ My Favorites",
        "📖 Reading Progress",
        "🎯 Reading Challenge",
        "🎲 Random Discovery",
        "🌾 Agriculture Resources"   # new section for Ag students
    ])
    
    if st.sidebar.button("🚪 Logout", key="logout_btn"):
        st.session_state.logged_in = False
        st.session_state.current_username = ""
        st.session_state.current_name = ""
        st.session_state.user_data = None
        st.rerun()
    
    st.markdown("<h1 style='text-align: center;'>📖 Your Digital Library</h1>", unsafe_allow_html=True)
    
    # ===== SEARCH BOOKS =====
    if menu == "🔍 Search Books":
        col1, col2 = st.columns([3,1])
        with col1:
            query = st.text_input("🔍 Search by title, author, or keyword", placeholder="e.g., agriculture, science, computer", key="search_query")
        with col2:
            subjects = ["All", "Science", "Technology", "Mathematics", "Economics", "Geography", "Political Science", "Computers", "Agriculture", "Biology", "Chemistry", "Physics"]
            subject_filter = st.selectbox("📂 Subject", subjects, key="subject_filter")
        
        if query:
            if st.button("Search", key="search_btn"):
                with st.spinner("Searching thousands of free books..."):
                    results = search_books(query, subject_filter if subject_filter != "All" else None, limit=40)
                    st.session_state.search_results = results
                    st.session_state.selected_book = None
        
        if st.session_state.search_results:
            st.subheader(f"📚 Found {len(st.session_state.search_results)} books")
            for book in st.session_state.search_results:
                with st.container():
                    colA, colB, colC = st.columns([1, 4, 1])
                    with colA:
                        if book["cover"]:
                            st.image(book["cover"], width=80)
                        else:
                            st.markdown("📖")
                    with colB:
                        st.markdown(f"**{book['title']}**  \n*{book['authors']}*  \n_{book['subjects']}_")
                    with colC:
                        if st.button("Read Now", key=f"read_{book['id']}"):
                            st.session_state.selected_book = book
                        if st.button("⭐ Favorite", key=f"fav_{book['id']}"):
                            favs = st.session_state.user_data.get('favorites', [])
                            if book['id'] not in favs:
                                favs.append(book['id'])
                                update_user_field(st.session_state.current_username, 'favorites', favs)
                                st.success("Added to favorites!")
                            else:
                                st.info("Already in favorites.")
                    st.markdown("<hr>", unsafe_allow_html=True)
            
            if st.session_state.selected_book:
                book = st.session_state.selected_book
                st.markdown(f"### Now Reading: {book['title']}")
                link = book["text_link"]
                if "text/plain" in str(link) or link.endswith(".txt"):
                    plain = fetch_plain_text(link)
                    if plain:
                        st.markdown(f"<pre>{plain[:50000]}...</pre>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"[📖 Open in new tab]({link})")
                elif "application/pdf" in link:
                    viewer = f"https://docs.google.com/viewer?embedded=true&url={link}"
                    st.markdown(f'<iframe src="{viewer}" width="100%" height="600"></iframe>', unsafe_allow_html=True)
                    st.markdown(f"[📄 Open PDF]({link})")
                else:
                    st.markdown(f'<iframe src="{link}" width="100%" height="600"></iframe>', unsafe_allow_html=True)
                    st.markdown(f"[🔗 Open in new tab]({link})")
    
    # ===== MY FAVORITES =====
    elif menu == "⭐ My Favorites":
        fav_ids = st.session_state.user_data.get('favorites', [])
        if not fav_ids:
            st.info("You haven't added any favorites yet. Search for books and click the ⭐ button.")
        else:
            all_favs = []
            for fid in fav_ids:
                res = search_books(f"id={fid}", limit=1)
                if res:
                    all_favs.extend(res)
            for book in all_favs:
                colA, colB, colC = st.columns([1,4,1])
                with colA:
                    if book.get("cover"):
                        st.image(book["cover"], width=80)
                with colB:
                    st.markdown(f"**{book['title']}**  \n*{book['authors']}*")
                with colC:
                    if st.button("Read", key=f"fav_read_{book['id']}"):
                        st.session_state.selected_book = book
                st.markdown("<hr>", unsafe_allow_html=True)
    
    # ===== READING PROGRESS =====
    elif menu == "📖 Reading Progress":
        progress = st.session_state.user_data.get('reading_progress', {})
        if not progress:
            st.info("You haven't tracked any reading progress yet.")
        else:
            for book_id, pct in progress.items():
                st.write(f"📘 Book ID {book_id}: {pct}% complete")
        with st.form("progress_form"):
            book_id_input = st.text_input("Book ID (the number from search results)")
            percent = st.slider("Percentage completed", 0, 100, 0)
            if st.form_submit_button("Update Progress"):
                if book_id_input:
                    prog = st.session_state.user_data.get('reading_progress', {})
                    prog[str(book_id_input)] = percent
                    update_user_field(st.session_state.current_username, 'reading_progress', prog)
                    st.success("Progress saved!")
    
    # ===== READING CHALLENGE =====
    elif menu == "🎯 Reading Challenge":
        challenge = st.session_state.user_data.get('challenge', {"goal": 0, "completed": 0})
        with st.form("challenge_goal_form"):
            goal = st.number_input("Set your reading goal (number of books this month)", min_value=0, max_value=100, value=challenge["goal"])
            if st.form_submit_button("Set Goal"):
                challenge["goal"] = goal
                update_user_field(st.session_state.current_username, 'challenge', challenge)
                st.success("Goal updated!")
        with st.form("challenge_progress_form"):
            completed = st.number_input("Books completed so far", min_value=0, max_value=challenge["goal"], value=challenge["completed"])
            if st.form_submit_button("Update Completed"):
                challenge["completed"] = completed
                update_user_field(st.session_state.current_username, 'challenge', challenge)
                st.success("Progress updated!")
        if challenge["goal"] > 0:
            st.progress(challenge["completed"] / challenge["goal"])
            st.write(f"{challenge['completed']} / {challenge['goal']} books")
            if challenge["completed"] >= challenge["goal"] and challenge["goal"] > 0:
                st.balloons()
                st.success("🎉 Congratulations! You've achieved your reading challenge!")
    
    # ===== RANDOM DISCOVERY =====
    elif menu == "🎲 Random Discovery":
        if st.button("🎲 Surprise Me with a Random Book"):
            with st.spinner("Finding a random book for you..."):
                books = get_random_books(limit=20)
                if books:
                    book = random.choice(books)
                    st.session_state.selected_book = book
                    st.markdown(f"### 📖 {book['title']}")
                    st.markdown(f"*by {book['authors']}*")
                    st.markdown(f"**Topics:** {book['subjects']}")
                    if book["cover"]:
                        st.image(book["cover"], width=150)
                    if st.button("Read This Book", key="read_random"):
                        st.session_state.selected_book = book
                        st.rerun()
                else:
                    st.warning("Could not fetch random books. Try again later.")
        if st.session_state.selected_book and st.session_state.selected_book.get("text_link"):
            book = st.session_state.selected_book
            link = book["text_link"]
            if "text/plain" in str(link) or link.endswith(".txt"):
                plain = fetch_plain_text(link)
                if plain:
                    st.markdown(f"<pre>{plain[:50000]}...</pre>", unsafe_allow_html=True)
                else:
                    st.markdown(f"[📖 Open in new tab]({link})")
            else:
                st.markdown(f'<iframe src="{link}" width="100%" height="600"></iframe>', unsafe_allow_html=True)
                st.markdown(f"[🔗 Open in new tab]({link})")
    
    # ===== AGRICULTURE RESOURCES (NEW) =====
    elif menu == "🌾 Agriculture Resources":
        st.markdown("""
        <div class='announcement-card'>
            <h3>🌾 IAAS-UG Academic Resources</h3>
            <p><strong>Dear colleagues,</strong></p>
            <p>We're happy to share that the Academic Affairs Committee has compiled lecture slides and past questions for all levels into one Google Drive folder for easy access and a better study experience.</p>
            <p>📂 <strong>Access your materials here:</strong><br>
            <a href='https://bit.ly/4kHrI2E' target='_blank'>👉 https://bit.ly/4kHrI2E</a></p>
            <p><em>Please note that this folder is still a work in progress. Materials will be updated continuously, so if you don’t find a document yet, kindly check back later.</em></p>
            <p>If a material you need is not currently available, you may:</p>
            <ul>
                <li>Check the IAAS academic Telegram page: <a href='https://bit.ly/3O6amAi' target='_blank'>https://bit.ly/3O6amAi</a></li>
                <li>Or reach out to the Academic Affairs Committee via <strong>0204640630</strong> (WhatsApp only)</li>
            </ul>
            <p>This same number can also be used to share any academic concerns or challenges you may be facing.</p>
            <p>We hope this makes your academic work a bit easier, and we’ll keep improving the resources with time.</p>
            <p>©️ IAAS-UG Academic Affairs Committee</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Also embed a quick search for agriculture books inside the same page
        st.markdown("### 📚 Or search for agriculture books below")
        ag_query = st.text_input("Search agriculture books", placeholder="e.g., soil science, crop production", key="ag_search")
        if ag_query:
            with st.spinner("Searching..."):
                ag_results = search_books(ag_query, subject="Agriculture", limit=20)
                if ag_results:
                    for book in ag_results:
                        with st.container():
                            colA, colB = st.columns([1,4])
                            with colA:
                                if book["cover"]:
                                    st.image(book["cover"], width=80)
                            with colB:
                                st.markdown(f"**{book['title']}**  \n*{book['authors']}*")
                                if st.button("Read", key=f"ag_read_{book['id']}"):
                                    st.session_state.selected_book = book
                            st.markdown("<hr>", unsafe_allow_html=True)
                else:
                    st.info("No agriculture books found. Try different keywords.")
    
    # Footer
    st.markdown("---")
    st.markdown("<div class='footer'>📢 Hafisu Mahamoud – University of Ghana, BSc Agriculture – Free Digital Library for All Students</div>", unsafe_allow_html=True)