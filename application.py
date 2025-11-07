from app import app

# WSGI application entry point for Elastic Beanstalk
application = app

if __name__ == "__main__":
    application.run()