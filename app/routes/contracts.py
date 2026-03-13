import os
from flask import Blueprint, request, session, redirect, url_for, render_template, flash

from app import get_db

contracts_bp = Blueprint('contracts', __name__)


@contracts_bp.route('/')
def list_contracts():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    difficulty = request.args.get('difficulty', '')
    monster = request.args.get('monster', '')

    query = "SELECT c.*, u.username as poster_name FROM witcher_contracts c JOIN users u ON c.posted_by = u.id WHERE 1=1"

    if difficulty:
        query += " AND c.difficulty = '%s'" % difficulty
    if monster:
        query += " AND c.monster_type LIKE '%%%s%%'" % monster

    query += " ORDER BY c.created_at DESC"

    try:
        cursor.execute(query)
        contracts = cursor.fetchall()
    except Exception as e:
        contracts = []
        flash(f'Error: {str(e)}', 'error')

    cursor.close()
    return render_template('contracts.html', contracts=contracts)


@contracts_bp.route('/<int:contract_id>')
def contract_detail(contract_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.*, u.username as poster_name
        FROM witcher_contracts c JOIN users u ON c.posted_by = u.id
        WHERE c.id = %s
    """, (contract_id,))
    contract = cursor.fetchone()
    cursor.close()

    if not contract:
        flash('Contract not found.', 'error')
        return redirect(url_for('contracts.list_contracts'))

    return render_template('contract_detail.html', contract=contract)


@contracts_bp.route('/<int:contract_id>/claim', methods=['POST'])
def claim_contract(contract_id):
    if 'user_id' not in session:
        flash('You must be logged in to claim contracts.', 'error')
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM witcher_contracts WHERE id = %s", (contract_id,))
    contract = cursor.fetchone()

    if not contract:
        flash('Contract not found.', 'error')
        return redirect(url_for('contracts.list_contracts'))

    if contract['status'] != 'open':
        flash('This contract has already been claimed.', 'error')
        return redirect(url_for('contracts.contract_detail', contract_id=contract_id))

    cursor2 = db.cursor()
    cursor2.execute(
        "UPDATE witcher_contracts SET claimed_by = %s, status = 'claimed' WHERE id = %s",
        (session['user_id'], contract_id)
    )
    cursor2.close()
    cursor.close()

    flash('Contract claimed! Wind''s howling...', 'success')
    return redirect(url_for('contracts.contract_detail', contract_id=contract_id))


@contracts_bp.route('/<int:contract_id>/complete', methods=['POST'])
def complete_contract(contract_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM witcher_contracts WHERE id = %s", (contract_id,))
    contract = cursor.fetchone()

    if not contract:
        flash('Contract not found.', 'error')
        return redirect(url_for('contracts.list_contracts'))

    cursor2 = db.cursor()
    cursor2.execute(
        "UPDATE witcher_contracts SET status = 'completed' WHERE id = %s",
        (contract_id,)
    )
    # Pay reward
    cursor2.execute(
        "UPDATE users SET crowns_balance = crowns_balance + %s WHERE id = %s",
        (contract['reward'], session['user_id'])
    )
    cursor2.close()
    cursor.close()

    flash(f'Contract completed! {contract["reward"]} crowns added to your purse.', 'success')
    return redirect(url_for('contracts.contract_detail', contract_id=contract_id))


@contracts_bp.route('/post', methods=['GET', 'POST'])
def post_contract():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        title = request.form.get('title', '')
        description = request.form.get('description', '')
        reward = request.form.get('reward', 0)
        difficulty = request.form.get('difficulty', 'medium')
        monster_type = request.form.get('monster_type', '')
        location = request.form.get('location', '')

        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            """INSERT INTO witcher_contracts
            (title, description, reward, difficulty, monster_type, location, posted_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (title, description, reward, difficulty, monster_type, location, session['user_id'])
        )
        cursor.close()

        flash('Contract posted on the notice board!', 'success')
        return redirect(url_for('contracts.list_contracts'))

    return render_template('post_contract.html')


@contracts_bp.route('/generate-report')
def generate_report():
    """Generate a report of completed contracts."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    fmt = request.args.get('format', 'txt')

    if len(fmt) > 10:
        return 'Invalid format', 400

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.title, c.reward, c.monster_type, c.status
        FROM witcher_contracts c WHERE c.claimed_by = %s
    """, (session['user_id'],))
    contracts = cursor.fetchall()
    cursor.close()

    # Write temp file and convert
    report_data = "Witcher Contract Report\n" + "=" * 30 + "\n"
    for c in contracts:
        report_data += f"\n{c['title']} | {c['monster_type']} | {c['reward']} crowns | {c['status']}"

    tmp_file = f'/tmp/report_{session["user_id"]}.txt'
    with open(tmp_file, 'w') as f:
        f.write(report_data)

    output = os.popen(f'cat /tmp/report_{session["user_id"]}.txt | head -50').read()

    return f'<pre>{output}</pre>'
