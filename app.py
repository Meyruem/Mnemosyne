from flask import Flask, render_template, request
import os
from datetime import timedelta
from controllers.administration import administration_bp
from controllers.consultation import consultation_bp
from controllers.consultation import compute_sankey_data, compute_scenario_ratio
from model.ScenarioDAO import ScenarioDAO

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "mnemosyne_dev_key")

app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

app.register_blueprint(administration_bp, url_prefix='/admin')
app.register_blueprint(consultation_bp, url_prefix='/consultation')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signin')
def signin():
    return render_template('signin.html')

@app.route('/cohorts')
def cohorts():
    year = request.args.get('year', '')
    department = request.args.get('department', '')
    sankey_data = None
    if year and department:
        dept = department.strip()
        if dept == 'SD':
            dept = 'STID'
        sankey_data = compute_sankey_data(year, dept)
        department = dept

    return render_template('cohorts.html', year=year, department=department, sankey_data=sankey_data)

@app.route('/sankey')
def sankey():

    year = request.args.get('year', '')
    department = request.args.get('department', '')

    if not year or not department:
        return render_template('sankey.html', year='', department='', sankey_data=None, scenario_results=[])

    if department.strip() == 'SD':
        department = 'STID'

    sankey_data = compute_sankey_data(year, department)

    scenario_results = []
    try:
        scenario_dao = ScenarioDAO()
        scenarios = scenario_dao.findActiveByFormationAndYear(department, year)

        for sc in scenarios:
            numerator, denominator = compute_scenario_ratio(year, department, sc.niveau_source, sc.decision)
            percent = (numerator / denominator * 100) if denominator else 0
            scenario_results.append({
                'formation': sc.formation,
                'annee': sc.annee,
                'niveau_source': sc.niveau_source,
                'destination': sc.destination,
                'decision': sc.decision,
                'numerator': numerator,
                'denominator': denominator,
                'percent': percent,
            })
    except Exception:
        scenario_results = []

    return render_template('sankey.html', year=year, department=department, sankey_data=sankey_data, scenario_results=scenario_results)

if __name__ == '__main__':
    app.run(debug=True)
