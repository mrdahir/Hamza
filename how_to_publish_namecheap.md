# Guide: Publishing Django to Namecheap Shared Hosting

This guide outlines the steps to deploy your Django application (with Tailwind CSS) to Namecheap Shared Hosting using cPanel.

## Prerequisites
- Namecheap Shared Hosting account (Stellar, Stellar Plus, etc.)
- Domain name pointed to Namecheap
- Local project prepared (migrations applied, dependencies listed in `requirements.txt`)

---

## Step 1: Local Preparation

Before uploading, prepare your project for a production environment.

1.  **Build Tailwind CSS**:
    Since shared hosting might not have Node.js easily accessible for runtime compilation, build your CSS locally:
    ```bash
    python manage.py tailwind build
    ```

2.  **Update `config/settings.py`**:
    - Set `DEBUG = False`.
    - Update `ALLOWED_HOSTS`:
      ```python
      ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']
      ```
    - Configure Static Files:
      ```python
      import os
      STATIC_URL = 'static/'
      STATIC_ROOT = os.path.join(BASE_DIR, 'static_files')
      ```

3.  **Collect Static Files**:
    ```bash
    python manage.py collectstatic
    ```

4.  **Zip Your Project**:
    Zip your project files. **Exclude** the following to save space and avoid conflicts:
    - `.venv/`
    - `node_modules/`
    - `__pycache__/`
    - `.git/`

---

## Step 2: Create the Python Application in cPanel

1.  Log in to your **Namecheap cPanel**.
2.  Navigate to **Software** > **Setup Python App**.
3.  Click **Create Application**.
4.  Configure the settings:
    - **Python version**: Select **3.10** or higher (Django 5.0+ requires 3.10+).
    - **Application root**: Path where files will live (e.g., `carwodeeqsan_app`).
    - **Application URL**: Your domain name.
    - **Application startup file**: `passenger_wsgi.py`.
    - **Application Entry point**: `application`.
5.  Click **Create**.
6.  **Copy the Activation Command** shown at the top (e.g., `source /home/user/virtualenv/.../bin/activate`).

---

## Step 3: Upload and Extract Files

1.  Go to cPanel **File Manager**.
2.  Navigate to your **Application root** folder (e.g., `carwodeeqsan_app`).
3.  **Upload** your project ZIP file and **Extract** it there.

---

## Step 4: Configure `passenger_wsgi.py`

Phusion Passenger needs this file to talk to Django. Create or edit `passenger_wsgi.py` in your application root:

```python
import os
import sys

# Add the project directory path to the system path
sys.path.insert(0, os.path.dirname(__file__))

# Point to your setting module
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

# Output application for Passenger
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

---

## Step 5: Install Dependencies and Migrate

1.  Open cPanel **Terminal**.
2.  Paste the **Activation Command** you copied in Step 2.
3.  Navigate to your app directory:
    ```bash
    cd ~/carwodeeqsan_app
    ```
4.  Install requirements:
    ```bash
    pip install -r requirements.txt
    ```
5.  Run migrations:
    ```bash
    python manage.py migrate
    ```

---

## Step 6: Static File Mapping

Shared hosting often serves files from `public_html`. You may need to create a symbolic link so the web server can find your static files:

```bash
ln -s /home/username/carwodeeqsan_app/static_files /home/username/public_html/static
```

---

## Step 7: Restart and Verify

1.  Go back to **Setup Python App** in cPanel.
2.  Click **Restart** on your application.
3.  Visit your domain in the browser.

> [!TIP]
> If you see a "500 Internal Server Error", check the `stderr.log` file in your application root or temporarily set `DEBUG = True` in `settings.py` to see the specific error.
