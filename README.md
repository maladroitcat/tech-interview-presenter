# Tech Interview Presenter

This is a tiny pocket project I spun up while interviewing at Red Hat so I could learn more about Ansible and Kubernetes. This app allows you  to type a project blurb into a single-
page form, it asks Anthropic’s Claude for a JSON slide deck, and the browser renders a clean slideshow you can demo live. There’s also a built-in “demo deck” that loads this
project’s own slides for your viewing pleasure.

---

## Prereqs Before Running

| Component | Version/Notes |
|-----------|---------------|
| Python    | 3.11 (anything that can run the `python:3.11-slim` base works) |
| NodePort access | Either open up the 192.168.49.0/24 host-only network or be ready to run `minikube service … --url` / `kubectl port-forward` |
| Anthropic API key | Keep it local—either set `ANTHROPIC_API_KEY` for dev or drop it into `k8s/secret.yml` before running Ansible |
| Docker/Colima, Minikube, kubectl, Ansible | The playbook expects all of these on your PATH |

---

## Local dev flow

1. **Install deps**

    ```bash
    python -m venv env
    source env/bin/activate
    pip install -r app/requirements.txt
    ```

2. **Expose the Anthropic key**

    ```bash
    echo "ANTHROPIC_API_KEY=YOUR_KEY_HERE" > .env
    # or export it in your shell
    ```

3. **Run Flask**

    ```bash
    python app/app.py
    # Server listens on http://localhost:5001
    ```

4. Hit `http://localhost:5001/`, paste a project description, click **Generate Slide Deck**.
5. Click **Toggle Demo Deck** to preload the sample JSON and jump straight to `/demo → /slideshow`.

---

## Docker quick test

```bash
docker build -t tech-interview-presenter:dev app/
docker run --rm -p 5001:5001 \
-e ANTHROPIC_API_KEY=YOUR_KEY_HERE \
tech-interview-presenter:dev
```

Same endpoints (`/`, `/demo`, `/slideshow`, `/health`) now hang off `http://localhost:5001`.

---

## Deploying with Ansible and Minikube

1. **Make sure Docker/Colima exposes ≥ 4 GB RAM** (Edit Docker Desktop Resources or `colima start --memory 4`).
2. **Fill in `k8s/secret.yml`** with your key (this file stays local; it’s gitignored).
3. **(Optional) Override resources**

    ```bash
    export MINIKUBE_CPUS=4
    export MINIKUBE_MEMORY=4096
    export PROJECT_ROOT=/Users/me/RedHat/tech-interview-presenter  # only if you run playbook elsewhere
    ```

4. **Run the playbook**

    ```bash
    ansible-playbook ansible/playbook.yml -i ansible/inventory/hosts.ini
    ```

    What it does:
    - `docker info` sanity checks
    - enforces the Docker memory ≥ `MINIKUBE_MEMORY`
    - `minikube start --driver=docker`
    - `eval $(minikube docker-env)` and `docker build -t tech-interview-presenter:latest app/`
    - `kubectl apply -f k8s/`
    - `kubectl rollout status deployment/tech-interview-presenter`
    - Prints `http://<minikube-ip>:<nodePort>` and probes it

5. **If the NodePort is unreachable (common on macOS/Colima)** the playbook reminds you to run:

    ```bash
    minikube service tech-interview-presenter-svc --url
    ```

    Keep that terminal open; it tunnels traffic to your Service. Alternatively, run:

    ```bash
    kubectl port-forward svc/tech-interview-presenter-svc 5001:80
    # then browse http://localhost:5001
    ```

---

## Debugging the playbook step-by-step

These commands mirror the role tasks so you can run them manually when something misbehaves:

```bash
docker info
docker info --format '{{.MemTotal}}'
minikube start --driver=docker --cpus=$MINIKUBE_CPUS --memory=$MINIKUBE_MEMORY
eval $(minikube docker-env)
docker build -t tech-interview-presenter:latest app/
kubectl apply -f k8s/
kubectl rollout status deployment/tech-interview-presenter
kubectl get pods -l app=tech-interview-presenter
kubectl logs deploy/tech-interview-presenter
```

If the rollout hangs, `kubectl describe pod <name>` will tell you whether the secret, image, or probes failed.

---

## Demo deck notes

- `/demo` renders `app/templates/demo.html`, shows the exact JSON stored in `DEMO_DATA` (`app/app.py`) and preloads it into `sessionStorage`.
- `/slideshow` always reads `sessionStorage.slideData`, so the demo button and real generations share the same renderer.
- Every slide bullet calls out the file it references so interviewers can trace decisions back to code quickly.

---

## Health endpoint

`GET /health` returns JSON like:

```json
{
    "status": "ok",
    "hostname": "tech-interview-presenter-85f944789c-kzs4f",
    "pod": "tech-interview-presenter-85f944789c-kzs4f"
}
```

In K8s the `POD_NAME` env var gets injected, so you can see which replica answered.

---
