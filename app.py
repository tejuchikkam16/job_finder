from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import os
import requests

app = Flask(__name__)
app.secret_key = "secret_key"

# Database configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'jobs.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Job model
class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    company = db.Column(db.String(200))
    location = db.Column(db.String(200))
    description = db.Column(db.Text)

with app.app_context():
    db.create_all()

    # Pre-fill local DB with Python jobs if empty
    if Job.query.count() == 0:
        python_jobs = [
            Job(title="Python Developer", company="Tech Solutions", location="Hyderabad",
                description="Develop and maintain Python applications."),
            Job(title="Backend Engineer (Python)", company="Innovatech", location="Remote",
                description="Work on backend systems using Python and Django."),
            Job(title="Fullstack Python Developer", company="SoftWorks", location="Berlin",
                description="Develop fullstack applications with Python, Flask, React.")
        ]
        db.session.bulk_save_objects(python_jobs)
        db.session.commit()

# Homepage + Search
@app.route('/')
def index():
    q = request.args.get('q', None)
    jobs = []

    # Try fetching from API
    if q:
        api_url = "https://arbeitnow.com/api/job-board-api"
        try:
            response = requests.get(api_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                all_jobs = data.get("data", [])

                # Relaxed & safe filter
                for job in all_jobs:
                    title = job.get('title', '').lower()
                    location = job.get('location', '').lower()
                    company = job.get('company_name', '').lower()
                    if q.lower() in title or q.lower() in location or q.lower() in company:
                        jobs.append({
                            'title': job.get('title'),
                            'company': job.get('company_name'),
                            'location': job.get('location'),
                            'description': job.get('description')
                        })
        except:
            print("API fetch failed")  # debug info

    # Fallback to local DB if API empty
    if not jobs and q:
        jobs = Job.query.filter(
            (Job.title.ilike(f'%{q}%')) |
            (Job.company.ilike(f'%{q}%')) |
            (Job.location.ilike(f'%{q}%'))
        ).all()

    return render_template('index.html', jobs=jobs, q=q)

# Add Job
@app.route('/add', methods=['GET', 'POST'])
def add_job():
    if request.method == 'POST':
        title = request.form['title']
        company = request.form['company']
        location = request.form['location']
        description = request.form['description']

        job = Job(title=title, company=company, location=location, description=description)
        db.session.add(job)
        db.session.commit()
        flash("Job added successfully!")
        return redirect(url_for('index'))
    return render_template('add_job.html')

# Edit Job
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_job(id):
    job = Job.query.get_or_404(id)
    if request.method == 'POST':
        job.title = request.form['title']
        job.company = request.form['company']
        job.location = request.form['location']
        job.description = request.form['description']
        db.session.commit()
        flash("Job updated successfully!")
        return redirect(url_for('index'))
    return render_template('edit_job.html', job=job)

# Delete Job
@app.route('/delete/<int:id>')
def delete_job(id):
    job = Job.query.get_or_404(id)
    db.session.delete(job)
    db.session.commit()
    flash("Job deleted successfully!")
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
