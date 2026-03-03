from app.database import SessionLocal
from app import models

db = SessionLocal()
print(models.Review)  # Should print <class 'app.models.Review'>
reviews = db.query(models.Review).all()
print(reviews)
db.close()