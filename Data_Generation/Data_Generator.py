"""Generate mock job postings. Standard library only."""
import json
import random
from datetime import date, timedelta

NUM_RECORDS = 200
SEED = 42  # change for a different dataset, or set to None for random every run

# category: (department, titles, required skills, preferred skills, responsibilities, description focus)
ROLES = {
    "Artificial Intelligence": (
        "Engineering",
        ["Generative AI Engineer", "AI Engineer", "LLM Engineer", "NLP Engineer"],
        ["Python", "RAG", "LangChain", "FastAPI", "SQL", "Vector Databases", "Prompt Engineering"],
        ["LangGraph", "Docker", "PostgreSQL", "AWS", "Kubernetes", "Hugging Face"],
        ["Develop and maintain RAG pipelines", "Build LLM-powered AI agents",
         "Integrate embedding models and vector databases", "Evaluate retrieval and generation quality",
         "Develop scalable backend APIs", "Monitor model latency and cost"],
        "LLM-powered applications, semantic search systems and production-ready RAG pipelines",
    ),
    "Data Engineering": (
        "Data",
        ["Data Engineer", "Associate Data Engineer", "ETL Developer", "Big Data Engineer"],
        ["Python", "SQL", "Spark", "ETL", "Data Modeling", "Databricks", "Airflow"],
        ["dbt", "Kafka", "Snowflake", "AWS", "Azure", "Delta Lake"],
        ["Build and maintain data pipelines", "Design data warehouse models",
         "Optimize Spark jobs and SQL queries", "Implement data quality checks",
         "Orchestrate batch workflows", "Document data lineage"],
        "reliable data pipelines, warehouses and analytics-ready datasets",
    ),
    "Data Analytics": (
        "Analytics",
        ["Data Analyst", "Business Intelligence Analyst", "Product Analyst"],
        ["SQL", "Excel", "Power BI", "Python", "Statistics", "Data Visualization"],
        ["Tableau", "Looker", "dbt", "A/B Testing", "Snowflake"],
        ["Build dashboards and reports", "Analyze business and product metrics",
         "Present insights to stakeholders", "Define and track KPIs",
         "Clean and validate datasets", "Support experiment analysis"],
        "dashboards, reporting and insights that guide business decisions",
    ),
    "Software Development": (
        "Engineering",
        ["Backend Developer", "Frontend Developer", "Full Stack Developer", "Software Engineer"],
        ["Java", "Python", "JavaScript", "React", "REST APIs", "SQL", "Git"],
        ["TypeScript", "Docker", "Spring Boot", "Redis", "AWS", "CI/CD"],
        ["Design and develop application features", "Write unit and integration tests",
         "Participate in code reviews", "Develop scalable backend APIs",
         "Fix production issues", "Improve application performance"],
        "scalable, well-tested web applications and services",
    ),
    "Cloud and DevOps": (
        "Infrastructure",
        ["DevOps Engineer", "Cloud Engineer", "Site Reliability Engineer"],
        ["Linux", "AWS", "Docker", "Kubernetes", "CI/CD", "Terraform", "Bash"],
        ["Ansible", "Prometheus", "Grafana", "Azure", "Python", "Helm"],
        ["Manage cloud infrastructure", "Build CI/CD pipelines",
         "Automate provisioning with infrastructure as code", "Monitor system reliability",
         "Respond to incidents", "Optimize cloud costs"],
        "secure, automated and highly available cloud infrastructure",
    ),
}

# level: (min_years range, years span, salary floor range in INR)
LEVELS = {
    "entry_level": ((0, 1), 2, (400_000, 800_000)),
    "mid_level": ((2, 4), 3, (900_000, 1_800_000)),
    "senior_level": ((5, 8), 4, (2_000_000, 3_500_000)),
}

LOCATIONS = [("Bengaluru", "Karnataka"), ("Chennai", "Tamil Nadu"), ("Hyderabad", "Telangana"),
             ("Pune", "Maharashtra"), ("Mumbai", "Maharashtra"), ("Gurugram", "Haryana"),
             ("Noida", "Uttar Pradesh"), ("Coimbatore", "Tamil Nadu"), ("Kochi", "Kerala")]

EMPLOYMENT_TYPES = ["full_time", "contract", "internship"]
BENEFITS = ["Health insurance", "Flexible working hours", "Learning allowance", "Paid time off",
            "Performance bonus", "Remote work stipend", "Provident fund", "Certification reimbursement"]
FIELDS = ["Computer Science", "Artificial Intelligence", "Data Science",
          "Information Technology", "Electronics and Communication"]


def round_to(value, step=50_000):
    return int(round(value / step) * step)


def make_job(number):
    category = random.choice(list(ROLES))
    department, titles, required, preferred, duties, focus = ROLES[category]
    title = random.choice(titles)
    employment = random.choices(EMPLOYMENT_TYPES, weights=[80, 12, 8])[0]

    if employment == "internship" or title.startswith("Associate"):
        level = "entry_level"
    else:
        level = random.choices(list(LEVELS), weights=[50, 35, 15])[0]

    year_range, span, salary_range = LEVELS[level]
    min_years = random.randint(*year_range)
    max_years = min_years + span
    min_salary = round_to(random.randint(*salary_range))
    max_salary = round_to(min_salary * random.uniform(1.4, 2.0))

    if employment == "internship":
        title += " Intern"
        min_years, max_years = 0, 1
        # annualised stipend
        min_salary = round_to(random.randint(180_000, 360_000), 12_000)
        max_salary = min_salary + round_to(random.randint(60_000, 180_000), 12_000)

    city, state = random.choice(LOCATIONS)
    article = "an" if title[0] in "AEIOU" or title.startswith(("LLM", "NLP")) else "a"
    deadline = date(2027, 1, 1) + timedelta(days=random.randint(0, 180))

    return {
        "external_job_id": f"REC-JOB-{number:03d}",
        "job_title": title,
        "department": department,
        "job_category": category,
        "job_description": f"We are looking for {article} {title} to develop {focus}.",
        "employment_type": employment,
        "experience_level": level,
        "vacancies": random.randint(1, 10),
        "location": {
            "city": city,
            "state": state,
            "country": "India",
            "work_mode": random.choice(["onsite", "hybrid", "remote"]),
        },
        "experience": {"min_years": min_years, "max_years": max_years},
        "compensation": {
            "min_salary": min_salary,
            "max_salary": max_salary,
            "currency": "INR",
            "pay_period": "annual",
        },
        "skills": {
            "required": random.sample(required, 5),
            "preferred": random.sample([s for s in preferred if s not in required], 4),
        },
        "education": {
            "minimum_qualification": "Bachelor's degree",
            "preferred_fields": random.sample(FIELDS, 3),
        },
        "responsibilities": random.sample(duties, 5),
        "benefits": random.sample(BENEFITS, 3),
        "application_deadline": deadline.isoformat(),
    }


def main():
    random.seed(SEED)
    data = {
        "schema_version": "1.0",
        "jobs": [make_job(i) for i in range(1, NUM_RECORDS + 1)],
    }
    with open("mock_jobs.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    print(f"Wrote {len(data['jobs'])} records to mock_jobs.json")


if __name__ == "__main__":
    main()