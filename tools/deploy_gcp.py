import os
import subprocess
import sys

def load_env_vars(env_file: str = ".env") -> dict:
    """Parses local .env file into key-value pairs."""
    env_vars = {}
    if not os.path.exists(env_file):
        print(f"⚠️ Warning: {env_file} not found.")
        return env_vars
    
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip("'").strip('"')
            if key and val:
                env_vars[key] = val
    return env_vars

def run_cmd(cmd: str):
    print(f"-> Executing: {cmd}")
    res = subprocess.run(cmd, shell=True)
    if res.returncode != 0:
        print(f"❌ Command failed with exit code: {res.returncode}")
        sys.exit(res.returncode)

def main():
    # 1. Load env vars from .env
    env_vars = load_env_vars(".env")
    # Ensure production security overrides
    env_vars["ENVIRONMENT"] = "production"
    env_vars["ENABLE_SEED_ENDPOINT"] = "false"

    env_project_id = env_vars.get("GCP_PROJECT_ID")
    project_id = input(f"Enter GCP Project ID [default: {env_project_id}]: ").strip() or env_project_id
    if not project_id:
        print("GCP Project ID is required.")
        sys.exit(1)
    env_vars["GCP_PROJECT_ID"] = project_id

    env_region = env_vars.get("GCP_REGION")
    region = input(f"Enter GCP Region [default: {env_region}]: ").strip() or env_region
    if not region:
        print("GCP Region is required.")
        sys.exit(1)
    env_vars["GCP_REGION"] = region

    print("\n🚀 Starting GCP Cloud Run Deployment for Trilho...")

    # 2. Set project
    run_cmd(f"gcloud config set project {project_id}")

    # 3. Enable GCP Services (first time deploy)
    # print("-> Enabling Cloud Run & Cloud Build APIs...")
    # run_cmd("gcloud services enable run.googleapis.com cloudbuild.googleapis.com --quiet")

    env_flag = f'--set-env-vars "^;^{";".join([f"{k}={v}" for k, v in env_vars.items()])}"' if env_vars else ""

    # 4. Deploy to Cloud Run with injected env vars
    print(f"-> Injecting {len(env_vars)} environment variables from .env to Cloud Run...")
    deploy_cmd = (
        f"gcloud run deploy trilho-app "
        f"--source . "
        f"--region {region} "
        f"--platform managed "
        f"--cpu 1 "
        f"--memory 512Mi "
        f"--min-instances 0 "
        f"--max-instances 1 "
        f"--concurrency 30 "
        f"--timeout 30 "
        f"{env_flag} "
        f"--allow-unauthenticated"
    )
    run_cmd(deploy_cmd)

    print("\n✅ Deployment completed successfully with injected .env environment variables!")

if __name__ == "__main__":
    main()
