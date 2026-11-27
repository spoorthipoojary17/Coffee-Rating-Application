
import os
import sqlite3
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)

DB_NAME = os.environ.get("DATABASE_PATH", "coffee.db")

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS coffees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            votes INTEGER DEFAULT 0
        )
    """)

    count = conn.execute(
        "SELECT COUNT(*) FROM coffees"
    ).fetchone()[0]

    if count == 0:
        coffees = [
            (1, "Espresso", "Strong and rich coffee", 0),
            (2, "Cappuccino", "Coffee with creamy milk foam", 0),
            (3, "Latte", "Smooth and milky coffee", 0),
            (4, "Mocha", "Chocolate flavoured coffee", 0),
            (5, "Americano", "Bold black coffee", 0),
            (6, "Cold Coffee", "Refreshing chilled coffee", 0)
        ]

        conn.executemany(
            "INSERT INTO coffees VALUES (?, ?, ?, ?)",
            coffees
        )

    conn.commit()
    conn.close()


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Coffee Rating Application</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f8efe5;
            text-align: center;
            padding: 20px;
            color: #442719;
        }
        h1 { color: #6f3e22; }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 18px;
            max-width: 900px;
            margin: 25px auto;
        }
        .card {
            background: white;
            padding: 22px;
            border-radius: 14px;
            box-shadow: 0 3px 10px #0001;
        }
        .emoji { font-size: 45px; }
        button {
            background: #754323;
            color: white;
            border: none;
            padding: 11px 22px;
            border-radius: 8px;
            cursor: pointer;
        }
        button:disabled { opacity: 0.6; }
        .votes { font-weight: bold; }
        .leaderboard {
            background: white;
            max-width: 600px;
            margin: 25px auto;
            padding: 20px;
            border-radius: 14px;
        }
        .leader {
            display: flex;
            justify-content: space-between;
            padding: 12px;
            border-bottom: 1px solid #eee;
        }
    </style>
</head>
<body>
    <h1>☕ Coffee Rating Application</h1>
    <p>Choose your favourite coffee and vote for it!</p>

    <p id="message"></p>
    <div class="grid" id="coffeeGrid"></div>

    <div class="leaderboard">
        <h2>🏆 Top Coffee Leaderboard</h2>
        <div id="leaderboard"></div>
    </div>

<script>
async function loadCoffees() {
    const response = await fetch('/api/coffees');
    const coffees = await response.json();

    const grid = document.getElementById('coffeeGrid');
    grid.innerHTML = '';

    const emojis = ['☕', '🥛', '🧋', '🍫', '☕', '🧊'];

    coffees.forEach((coffee, index) => {
        const card = document.createElement('div');
        card.className = 'card';

        const emoji = document.createElement('div');
        emoji.className = 'emoji';
        emoji.textContent = emojis[index];

        const name = document.createElement('h2');
        name.textContent = coffee.name;

        const description = document.createElement('p');
        description.textContent = coffee.description;

        const votes = document.createElement('p');
        votes.className = 'votes';
        votes.textContent = 'Votes: ' + coffee.votes;

        const button = document.createElement('button');
        button.textContent = 'Vote Now';
        button.onclick = () => castVote(coffee.id, button);

        card.append(emoji, name, description, votes, button);
        grid.appendChild(card);
    });

    const leaderboard = document.getElementById('leaderboard');
    leaderboard.innerHTML = '';

    coffees.forEach((coffee, index) => {
        const row = document.createElement('div');
        row.className = 'leader';

        const rank = document.createElement('span');
        rank.textContent = (index + 1) + '. ' + coffee.name;

        const score = document.createElement('strong');
        score.textContent = coffee.votes + ' votes';

        row.append(rank, score);
        leaderboard.appendChild(row);
    });
}

async function castVote(coffeeId, button) {
    button.disabled = true;

    try {
        const response = await fetch('/api/vote', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({coffee_id: coffeeId})
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'Vote failed');
        }

        document.getElementById('message').textContent =
            'Vote recorded successfully!';

        await loadCoffees();
    } catch (error) {
        document.getElementById('message').textContent = error.message;
    }

    button.disabled = false;
}

loadCoffees();
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/coffees", methods=["GET"])
def get_coffees():
    conn = get_db()
    coffees = conn.execute(
        "SELECT * FROM coffees ORDER BY votes DESC, name ASC"
    ).fetchall()
    conn.close()

    return jsonify([dict(coffee) for coffee in coffees])


@app.route("/api/vote", methods=["POST"])
def cast_vote():
    data = request.get_json(silent=True) or {}
    coffee_id = data.get("coffee_id")

    if not isinstance(coffee_id, int) or isinstance(coffee_id, bool):
        return jsonify({"error": "A valid coffee_id is required"}), 400

    conn = get_db()
    cursor = conn.execute(
        "UPDATE coffees SET votes = votes + 1 WHERE id = ?",
        (coffee_id,)
    )

    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Coffee not found"}), 404

    conn.commit()

    result = conn.execute(
        "SELECT votes FROM coffees WHERE id = ?",
        (coffee_id,)
    ).fetchone()

    conn.close()

    return jsonify({
        "message": "Vote recorded successfully!",
        "votes": result["votes"]
    })


initialize_database()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
