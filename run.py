from app import create_app, db
import time
import sqlalchemy

app = create_app()

if __name__ == '__main__':
    retries = 5
    while retries > 0:
        try:
            with app.app_context():
                db.create_all()
                print("Base de donnees prete !")
                break
        except sqlalchemy.exc.OperationalError:
            retries -= 1
            print(f"En attente de MySQL... ({retries} essais restants)")
            time.sleep(3)

    app.run(host='0.0.0.0', port=5000, debug=False)
