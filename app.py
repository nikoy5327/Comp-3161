from flask import Flask
from flask_jwt_extended import JWTManager         
from db import init_app

from routes.auth       import auth_bp
from routes.courses    import courses_bp
from routes.enrollment import enrollment_bp
from routes.calendar   import calendar_bp
from routes.forums     import forums_bp
from routes.threads    import threads_bp
from routes.content    import content_bp
from routes.assignments import assignments_bp
from routes.reports    import reports_bp

from config import Config
print("DEBUG: Config imported successfully, type:", type(Config))   

def create_app():
    app = Flask(__name__)
    
    app.config.from_object(Config)

    jwt = JWTManager(app)               
    init_app(app)

    app.register_blueprint(auth_bp,        url_prefix="/api/auth")
    app.register_blueprint(courses_bp,     url_prefix="/api/courses")
    app.register_blueprint(enrollment_bp,  url_prefix="/api/enrollment")
    app.register_blueprint(calendar_bp,    url_prefix="/api/calendar")
    app.register_blueprint(forums_bp,      url_prefix="/api/forums")
    app.register_blueprint(threads_bp,     url_prefix="/api/threads")
    app.register_blueprint(content_bp,     url_prefix="/api/content")
    app.register_blueprint(assignments_bp, url_prefix="/api/assignments")
    app.register_blueprint(reports_bp,     url_prefix="/api/reports")

    
    @app.route('/routes')
    def list_routes():
        import urllib
        output = []
        for rule in app.url_map.iter_rules():
            methods = ','.join(rule.methods)
            line = urllib.parse.unquote(f"{rule.endpoint}: {rule} [{methods}]")
            output.append(line)
        return "<br>".join(output)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=8000)
