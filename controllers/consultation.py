from flask import Blueprint, render_template, request, jsonify
from service.CohorteService import CohorteService
import sqlite3
import os

consultation_bp = Blueprint('consultation', __name__)
cohorte_service = CohorteService()

@consultation_bp.route('/consultation')
def index():

    formations = cohorte_service.get_liste_formations()
    annees = cohorte_service.get_liste_annees()

    return render_template(
        'consultation/index.html',
        formations=formations,
        annees=annees
    )

@consultation_bp.route('/cohorte/<int:annee>/<string:formation>')
def afficher_cohorte(annee, formation):

    donnees = cohorte_service.get_donnees_cohorte(annee, formation)

    return render_template(
        'consultation/cohorte.html',
        annee=annee,
        formation=formation,
        donnees=donnees
    )

@consultation_bp.route('/cohorte/<int:annee>/<string:formation>/<string:filtre>')
def afficher_cohorte_filtree(annee, formation, filtre):

    donnees = cohorte_service.get_donnees_cohorte_filtrees(annee, formation, filtre)

    return render_template(
        'consultation/cohorte.html',
        annee=annee,
        formation=formation,
        filtre=filtre,
        donnees=donnees
    )

@consultation_bp.route('/cohorte/<int:annee>/iut')
def afficher_iut_complet(annee):

    donnees = cohorte_service.get_donnees_iut_complet(annee)

    return render_template(
        'consultation/cohorte_iut.html',
        annee=annee,
        donnees=donnees
    )

@consultation_bp.route('/api/cohorte/<int:annee>/<string:formation>')
def api_cohorte(annee, formation):

    donnees = cohorte_service.get_donnees_cohorte(annee, formation)
    return jsonify(donnees)

@consultation_bp.route('/api/cohorte_flux')
def api_cohorte_flux():

    year = request.args.get('year')
    department = request.args.get('department', '').strip()
    return jsonify(compute_cohorte_flux(year, department))

@consultation_bp.route('/api/sankey')
def api_sankey():

    year = request.args.get('year')
    department = request.args.get("department", "").strip()

    print(f"=== DIAGNOSTIC API SANKEY ===")
    print(f"Year reçu: '{year}'")
    print(f"Department reçu: '{department}'")

    if department == "SD":
        department = "STID"
        print(f"Department converti: SD → STID")

    if not year or not department:
        print("ERREUR: Paramètres manquants")
        return jsonify({
            'total': 0,
            'indicateurs': {},
            'sankey': []
        })

    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mnemosyne.db')
    print(f"Chemin absolu de la DB: {db_path}")

    if not os.path.exists(db_path):
        print("ERREUR: Base de données non trouvée")
        return jsonify({
            'total': 0,
            'indicateurs': {},
            'sankey': []
        })

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:

        year_filter = year
        if '/' in year:

            year_filter = year.split('/')[0]
        print(f"Year filtré: '{year_filter}'")

        query_total = """
        SELECT COUNT(DISTINCT e.id_etudiant) as total
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ?
        """

        print(f"Requête SQL totale: {query_total}")
        print(f"Paramètres: ({year_filter}, {department})")

        cursor.execute(query_total, (year_filter, department))
        total_result = cursor.fetchone()
        total = total_result['total'] if total_result else 0

        print(f"Total étudiants: {total}")

        if total == 0:
            print("ERREUR: Aucun étudiant trouvé")
            return jsonify({
                'total': 0,
                'indicateurs': {},
                'sankey': []
            })

        query_decisions = """
        SELECT p.decision_annee, COUNT(DISTINCT e.id_etudiant) as count
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ? AND p.decision_annee IS NOT NULL
        GROUP BY p.decision_annee
        ORDER BY count DESC
        """

        print(f"Requête SQL décisions: {query_decisions}")
        print(f"Paramètres: ({year_filter}, {department})")

        cursor.execute(query_decisions, (year_filter, department))
        decisions_results = cursor.fetchall()

        print(f"Nombre de lignes retournées: {len(decisions_results)}")

        decision_labels = {
            'ADM': 'Admis',
            'AJ': 'Ajourné',
            'PAS': 'Passage partiel',
            'RED': 'Redoublement',
            'NAR': 'Abandon',
            'ADJ': 'Admis jury',
            'DEF': 'Défaillant',
            'TFC': 'Transfert',
            'ABR': 'Abandon récent',
            'ATT': 'Attente',
            'PASD': 'Passage partiel',
            'ADSUP': 'Admission supérieure',
            'ABAN': 'Abandon',
            'ABL': 'Abandon long',
            'DEM': 'Démission',
            'PAS1NCI': 'Passage 1NCI'
        }

        indicateurs = {}
        sankey_flows = []
        sum_flows = 0

        for row in decisions_results:
            decision_code = row['decision_annee']
            count = row['count']

            print(f"Décision: {decision_code} = {count}")

            label = decision_labels.get(decision_code, decision_code)

            indicateurs[decision_code] = count
            sum_flows += count

            sankey_flows.append({
                'source': 'Total',
                'target': label,
                'value': count
            })

        print(f"=== VÉRIFICATION COHÉRENCE ===")
        print(f"Total étudiants: {total}")
        print(f"Somme des flows: {sum_flows}")
        print(f"Différence: {sum_flows - total}")

        if sum_flows > total:
            print(f"⚠️  WARNING: Somme des flows ({sum_flows}) > total ({total})")
            print("⚠️  Certains étudiants sont comptés plusieurs fois")
        elif sum_flows < total:
            print(f"⚠️  WARNING: Somme des flows ({sum_flows}) < total ({total})")
            print("⚠️  Certains étudiants n'ont pas de décision")
        else:
            print(f"✅ COHÉRENCE: Somme des flows = total ({total})")

        result = {
            'total': total,
            'indicateurs': indicateurs,
            'sankey': sankey_flows
        }

        print(f"Résultat JSON: {result}")
        print("=== FIN DIAGNOSTIC ===")

        return jsonify(result)

    except Exception as e:
        print(f"ERREUR EXCEPTION: {e}")
        return jsonify({
            'total': 0,
            'indicateurs': {},
            'sankey': []
        })
    finally:
        conn.close()

DEC_PASS     = {'ADM', 'ADSUP', 'ADJ', 'ADJR', 'PASD', 'PAS1NCI', 'CMP'}
DEC_REDOUBLE = {'RED', 'AJ', 'ATT', 'ATJ', 'ATB', 'RAT'}
DEC_ABANDON  = {'NAR', 'DEM', 'ABAN', 'DEF', 'ABL'}

def _categorie_decision(dec):
    if dec in DEC_PASS:
        return 'pass'
    if dec in DEC_REDOUBLE:
        return 'redouble'
    if dec in DEC_ABANDON:
        return 'abandon'
    return 'autre'

def compute_cohorte_flux(year, department):

    department = (department or '').strip()
    if department == 'SD':
        department = 'STID'
    if not year or not department:
        return {'nodes': [], 'links': [], 'meta': {'total': 0}}

    year_filter = str(year).split('/')[0] if '/' in str(year) else str(year)
    try:
        Y = int(year_filter)
    except ValueError:
        return {'nodes': [], 'links': [], 'meta': {'total': 0}}

    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mnemosyne.db')
    if not os.path.exists(db_path):
        return {'nodes': [], 'links': [], 'meta': {'total': 0}}

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT p.id_etudiant AS etu, si.annee_scolaire AS an,
                   si.numero_semestre AS sem, p.decision_annee AS dec
            FROM PARCOURS p
            JOIN SEMESTRE_INSTANCE si ON si.id_formsemestre = p.id_formsemestre
            JOIN FORMATION f          ON f.id_formation     = si.id_formation
            JOIN DEPARTEMENT d        ON d.id_departement   = f.id_departement
            WHERE d.acronyme = ? AND si.annee_scolaire BETWEEN ? AND ?
            """,
            (department, Y, Y + 2),
        ).fetchall()
    finally:
        conn.close()

    def niveau(sem):
        if sem in (1, 2):
            return 1
        if sem in (3, 4):
            return 2
        if sem in (5, 6):
            return 3
        return None

    syl = {}
    for r in rows:
        lv = niveau(r['sem'])
        if lv is None:
            continue
        key = (r['an'], lv)
        d = syl.setdefault(r['etu'], {})
        if key not in d or (d[key] is None and r['dec'] is not None):
            d[key] = r['dec']

    nodes, idx = [], {}

    def node(nid, label, col, ntype):
        if nid not in idx:
            idx[nid] = len(nodes)
            nodes.append({'id': nid, 'label': label, 'col': col, 'type': ntype, 'value': 0})
        return idx[nid]

    links = []

    def link(s, t, value, decision=None):
        if value > 0:
            links.append({'source': s, 'target': t, 'value': value, 'decision': decision})

    cohorte = [e for e, d in syl.items() if (Y, 1) in d]
    total = len(cohorte)
    if total == 0:
        return {'nodes': [], 'links': [], 'meta': {'total': 0, 'formation': department, 'year': str(year)}}

    max_year = max((r['an'] for r in rows), default=Y)

    from collections import Counter

    PASS = {'ADM': 'ADM', 'ADSUP': 'ADM', 'CMP': 'ADM',
            'PASD': 'PASD', 'PAS1NCI': 'PASD',
            'ADJ': 'ADJ', 'ADJR': 'ADJ'}

    cur = set(cohorte)
    col = 0
    for k in (1, 2, 3):
        annee_k = Y + (k - 1)
        if annee_k > max_year:
            break
        n_butk = node(f'BUT{k}', f'BUT{k} {department}', col, 'level')
        last = (k == 3) or (annee_k + 1 > max_year)

        buckets = {}
        for e in cur:
            dec = syl[e].get((annee_k, k))
            if dec in PASS:
                b = PASS[dec]
            elif dec in DEC_REDOUBLE:
                b = 'RED'
            elif dec is None:
                b = 'NULL'
            else:
                b = 'ABANDON'
            buckets.setdefault(b, []).append(e)

        suivant = set()

        def vers_abandon(n):
            if n > 0:
                na = node(f'abandon{k}', 'Abandon', col + 1, 'abandon')
                link(n_butk, na, n, decision='NAR')

        for blabel, studs in buckets.items():
            if blabel in ('ADM', 'PASD', 'ADJ'):
                if last:
                    n_dec = node(f'dec{k}_{blabel}', blabel, col + 1, 'decision')
                    nodes[n_dec]['value'] += len(studs)
                    link(n_butk, n_dec, len(studs), decision=blabel)
                    n_term = node('diplome' if k == 3 else f'admis{k}',
                                  'Diplômé' if k == 3 else f'Admis BUT{k}', col + 2, 'diplome')
                    link(n_dec, n_term, len(studs), decision=blabel)
                else:
                    cont = [e for e in studs if (annee_k + 1, k + 1) in syl[e]]
                    if cont:
                        n_dec = node(f'dec{k}_{blabel}', blabel, col + 1, 'decision')
                        nodes[n_dec]['value'] += len(cont)
                        link(n_butk, n_dec, len(cont), decision=blabel)
                        n_next = node(f'BUT{k+1}', f'BUT{k+1} {department}', col + 2, 'level')
                        link(n_dec, n_next, len(cont), decision=blabel)
                        suivant.update(cont)
                    vers_abandon(len(studs) - len(cont))
            elif blabel == 'RED':
                n_red = node(f'red{k}', f'Redoublant BUT{k}', col + 1, 'redouble')
                link(n_butk, n_red, len(studs), decision='RED')
            elif blabel == 'ABANDON':
                vers_abandon(len(studs))
            else:
                if last:
                    vers_abandon(len(studs))
                else:
                    cont = [e for e in studs if (annee_k + 1, k + 1) in syl[e]]
                    if cont:
                        n_p = node(f'dec{k}_POURSUITE', 'Poursuite', col + 1, 'decision')
                        nodes[n_p]['value'] += len(cont)
                        link(n_butk, n_p, len(cont), decision='POURSUITE')
                        n_next = node(f'BUT{k+1}', f'BUT{k+1} {department}', col + 2, 'level')
                        link(n_p, n_next, len(cont), decision='POURSUITE')
                        suivant.update(cont)
                    vers_abandon(len(studs) - len(cont))
        cur = suivant
        col += 2
        if not cur:
            break

    indic = Counter()
    for e in cohorte:
        dec = syl[e].get((Y, 1))
        if dec:
            indic[dec] += 1

    return {
        'nodes': nodes,
        'links': links,
        'meta': {
            'total': total,
            'formation': department,
            'year': str(year),
            'indicateurs': dict(indic),
        },
    }

def compute_scenario_ratio(year, department, niveau_source, decision):

    department = (department or '').strip()
    niveau_source = (niveau_source or '').strip()
    decision = (decision or '').strip()

    if department == 'SD':
        department = 'STID'

    if not year or not department or not niveau_source or not decision:
        return (0, 0)

    year_filter = year
    if '/' in year:
        year_filter = year.split('/')[0]

    niveau_to_semestre = {
        'BUT1': 1,
        'BUT2': 3,
        'BUT3': 5,
    }
    numero_semestre = niveau_to_semestre.get(niveau_source)
    if not numero_semestre:
        return (0, 0)

    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mnemosyne.db')
    if not os.path.exists(db_path):
        return (0, 0)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        query_den = """
        SELECT COUNT(DISTINCT e.id_etudiant) as total
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ? AND si.numero_semestre = ?
        """
        cursor.execute(query_den, (year_filter, department, numero_semestre))
        row = cursor.fetchone()
        denominator = row['total'] if row else 0

        if denominator == 0:
            return (0, 0)

        query_num = """
        SELECT COUNT(DISTINCT e.id_etudiant) as total
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ? AND si.numero_semestre = ? AND p.decision_annee = ?
        """
        cursor.execute(query_num, (year_filter, department, numero_semestre, decision))
        row = cursor.fetchone()
        numerator = row['total'] if row else 0

        return (numerator, denominator)
    finally:
        conn.close()

def compute_sankey_data(year, department):

    department = (department or '').strip()

    if department == 'SD':
        department = 'STID'

    if not year or not department:
        return {'total': 0, 'indicateurs': {}, 'sankey': []}

    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mnemosyne.db')
    if not os.path.exists(db_path):
        return {'total': 0, 'indicateurs': {}, 'sankey': []}

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        year_filter = year
        if '/' in year:
            year_filter = year.split('/')[0]

        query_total = """
        SELECT COUNT(DISTINCT e.id_etudiant) as total
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ?
        """
        cursor.execute(query_total, (year_filter, department))
        total_result = cursor.fetchone()
        total = total_result['total'] if total_result else 0

        if total == 0:
            return {'total': 0, 'indicateurs': {}, 'sankey': []}

        query_decisions = """
        SELECT p.decision_annee, COUNT(DISTINCT e.id_etudiant) as count
        FROM ETUDIANT e
        JOIN PARCOURS p ON e.etudid_scodoc = p.id_etudiant
        JOIN SEMESTRE_INSTANCE si ON p.id_formsemestre = si.id_formsemestre
        JOIN FORMATION f ON si.id_formation = f.id_formation
        JOIN DEPARTEMENT d ON f.id_departement = d.id_departement
        WHERE si.annee_scolaire = ? AND d.acronyme = ? AND p.decision_annee IS NOT NULL
        GROUP BY p.decision_annee
        ORDER BY count DESC
        """
        cursor.execute(query_decisions, (year_filter, department))
        decisions_results = cursor.fetchall()

        decision_labels = {
            'ADM': 'Admis',
            'AJ': 'Ajourné',
            'PAS': 'Passage partiel',
            'RED': 'Redoublement',
            'NAR': 'Abandon',
            'ADJ': 'Admis jury',
            'DEF': 'Défaillant',
            'TFC': 'Transfert',
            'ABR': 'Abandon récent',
            'ATT': 'Attente',
            'PASD': 'Passage partiel',
            'ADSUP': 'Admission supérieure',
            'ABAN': 'Abandon',
            'ABL': 'Abandon long',
            'DEM': 'Démission',
            'PAS1NCI': 'Passage 1NCI'
        }

        indicateurs = {}
        sankey_flows = []

        for row in decisions_results:
            decision_code = row['decision_annee']
            count = row['count']
            label = decision_labels.get(decision_code, decision_code)
            indicateurs[decision_code] = count
            sankey_flows.append({'source': 'Total', 'target': label, 'value': count, 'decision': decision_code})

        return {'total': total, 'indicateurs': indicateurs, 'sankey': sankey_flows}
    finally:
        conn.close()

@consultation_bp.route('/etudiant/<string:etudiant_id>')
def detail_etudiant(etudiant_id):

    etudiant = cohorte_service.get_details_etudiant(etudiant_id)

    return render_template(
        'consultation/etudiant.html',
        etudiant=etudiant
    )
