# Personal Diary Management System
**DevOps Mini-Project #23 | 2nd-Year CSE**

A secure web-based personal diary application demonstrating full-lifecycle DevOps practices: **Git version control**, **Automated Unit Testing with Pytest**, **Containerization with Docker**, and **Continuous Integration / Continuous Deployment (CI/CD) with Jenkins**.

---

## 📌 Project Architecture

```mermaid
flowchart LR
    Dev["Developer (VS Code)"] -->|"git push"| GitHub["GitHub Repository"]
    GitHub -->|"Webhook / Poll SCM"| Jenkins["Jenkins CI/CD Pipeline"]
    
    subgraph JenkinsStages ["Jenkins Pipeline Stages"]
        S1["1. Checkout"] --> S2["2. Install Deps"]
        S2 --> S3["3. Pytest Automated Tests"]
        S3 --> S4["4. Docker Build"]
        S4 --> S5["5. Docker Deploy"]
        S5 --> S6["6. Health Check"]
    end

    Jenkins --> JenkinsStages
    JenkinsStages -->|"Runs Container"| Docker["Docker Engine (Port 5000)"]
    Docker -->|"Live Web App"| User["End User / Browser"]
```

---

## 🛠️ Tech Stack & DevOps Tools

- **Backend:** Python Flask 3.x
- **Database:** SQLite 3 (Lightweight, zero-configuration persistence)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons
- **Version Control:** Git & GitHub
- **Testing:** Pytest (Unit tests, authentication tests, CRUD tests)
- **Containerization:** Docker (`python:3.11-slim`)
- **CI/CD:** Jenkins (Declarative `Jenkinsfile` with 6 stages)
- **Monitoring:** Docker logs, container status, and `/health` REST endpoint

---

## 🚀 Step 1: Open and Run Locally in VS Code

### 1.1 Open Folder in VS Code
1. Open VS Code.
2. Go to **File** $\rightarrow$ **Open Folder...**
3. Select this folder: `personal-diary-system`

### 1.2 Open Integrated Terminal
Press ``Ctrl + ` `` (Backtick) or click **Terminal** $\rightarrow$ **New Terminal**.

### 1.3 Create and Activate Virtual Environment
In the VS Code terminal (PowerShell or Bash):

```powershell
# Create virtual environment
python -m venv venv

# Activate on Windows PowerShell:
.\venv\Scripts\Activate.ps1
# (If execution policy error occurs, run: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass)

# Or activate on Git Bash / Linux / macOS:
# source venv/bin/activate
```

### 1.4 Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 1.5 Run the Application Locally
```bash
python app.py
```
Open your browser and navigate to:
👉 **`http://localhost:5000`**

- Click **Register** to create a test user (e.g., `student` / `password123`).
- Log in, create a diary entry, edit it, search entries, and test deleting.
- Verify health check endpoint: **`http://localhost:5000/health`**

---

## 🧪 Step 2: Automated Testing with Pytest

Run automated tests to verify the authentication and CRUD logic before containerizing:

```bash
pytest -v
```
To generate test XML reports (used by Jenkins):
```bash
pytest --junitxml=test-results.xml
```

All 7 test cases should pass:
- `test_health_check`
- `test_unauthorized_redirect`
- `test_user_registration`
- `test_user_registration_mismatched_password`
- `test_login_and_logout`
- `test_crud_diary_entries`
- `test_user_data_isolation`

---

## 🐳 Step 3: Docker Containerization

Make sure **Docker Desktop** is running on your machine.

### 3.1 Build the Docker Image
```bash
docker build -t personal-diary-app:latest .
```

### 3.2 Run the Docker Container
```bash
docker run -d -p 5000:5000 --name personal-diary-container personal-diary-app:latest
```

### 3.3 Verify Container Execution
```bash
# Check if container is running
docker ps

# Check application logs
docker logs personal-diary-container

# Test health check in terminal
curl http://localhost:5000/health
```
Access the application at `http://localhost:5000`.

### 3.4 Stop & Clean Container (When needed)
```bash
docker stop personal-diary-container
docker rm personal-diary-container
```

---

## 🐙 Step 4: Push to Git and GitHub

In your project folder in VS Code terminal:

```bash
git init
git add .
git commit -m "Initial commit: Personal Diary app with Pytest, Dockerfile, and Jenkinsfile"

# Create a new repository on your GitHub account (e.g. personal-diary-system)
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/personal-diary-system.git
git push -u origin main
```

---

## ⚙️ Step 5: Jenkins CI/CD Pipeline Setup

### 5.1 Prerequisites in Jenkins
Ensure the following plugins are installed in Jenkins (*Manage Jenkins $\rightarrow$ Plugins*):
- **Git Plugin**
- **Pipeline Plugin**
- **JUnit Plugin** (for test reporting)

### 5.2 Create Pipeline Job
1. Open Jenkins at `http://localhost:8080`.
2. Click **New Item**.
3. Enter item name: `Personal-Diary-Pipeline`.
4. Select **Pipeline** and click **OK**.

### 5.3 Configure Pipeline from SCM
1. In the job configuration, scroll down to the **Pipeline** section.
2. In the **Definition** dropdown, choose: **Pipeline script from SCM**.
3. Select **SCM**: `Git`.
4. In **Repository URL**, paste your GitHub repo URL (e.g., `https://github.com/<username>/personal-diary-system.git`).
5. In **Branch Specifier**, ensure it is `*/main` (or `*/master`).
6. In **Script Path**, make sure it says `Jenkinsfile`.
7. Click **Save**.

### 5.4 Run the Pipeline
1. Click **Build Now** on the left menu.
2. Click on the build number (`#1`) $\rightarrow$ **Console Output** to observe each stage execute:
   - `Checkout` $\rightarrow$ Clones GitHub repository.
   - `Install Dependencies` $\rightarrow$ Installs requirements.
   - `Test` $\rightarrow$ Executes Pytest suite and records test results.
   - `Build` $\rightarrow$ Builds Docker image `personal-diary-app`.
   - `Deploy` $\rightarrow$ Runs container on port 5000.
   - `Verify & Health Check` $\rightarrow$ Queries `/health` endpoint.

---

## 🔍 Step 6: Troubleshooting Demonstration (Requirement #6)

To fulfill the mandatory evaluation requirement for **Troubleshooting / Error Handling**:

### The Scenario: Safe Intentional Error
1. In `tests/test_app.py`, change line 31:
   ```python
   # Intentionally introduce a failing assertion
   assert response.status_code == 500  # Expected was 200
   ```
2. Commit and push:
   ```bash
   git commit -am "test: introduce intentional failure for troubleshooting demo"
   git push
   ```
3. Trigger Jenkins build:
   - The **Test** stage fails with a RED build.
   - Show the evaluator the **Console Output** where Pytest shows `FAILED tests/test_app.py::test_health_check`.
4. Fix the bug:
   - Restore `assert response.status_code == 200`.
   - Commit & push:
   ```bash
   git commit -am "fix: restore expected health check status code"
   git push
   ```
5. Rerun the pipeline:
   - The pipeline passes with GREEN status.
   - This cleanly proves your understanding of CI/CD build break detection and resolution!

---

## 📊 Step 7: Monitoring (Requirement #7)

Demonstrate application monitoring using:
1. **Container Health & Status:**
   ```bash
   docker ps --filter "name=personal-diary-container"
   ```
2. **Container Logs:**
   ```bash
   docker logs -f personal-diary-container
   ```
3. **Application Metrics / Availability:**
   - Query `http://localhost:5000/health` returning JSON uptime and status.
   - Inspect HTTP status codes in Docker access logs for incoming requests.

---

## 💡 Viva / Evaluation Quick Cheat Sheet

- **Q: Why use SQLite for this mini-project?**
  *A:* SQLite is serverless, zero-configuration, and stores data in a local file. This eliminates external DB server dependencies and ensures fast Docker builds and zero setup friction.
- **Q: What is the purpose of `.dockerignore`?**
  *A:* It prevents unnecessary files like `.git`, `venv/`, and `__pycache__` from being copied into the Docker image, drastically reducing image size and build time.
- **Q: What are the stages in your Jenkinsfile?**
  *A:* Checkout (fetch code), Install Dependencies, Test (run pytest), Build (docker build), Deploy (docker run), and Verify (health check).
- **Q: How does CI/CD improve software delivery?**
  *A:* It automates testing and deployment on every code push, catching bugs early before production and ensuring repeatable, reliable deployments.
