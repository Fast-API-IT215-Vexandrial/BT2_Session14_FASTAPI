import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import List

# =====================================================================
# 1. CẤU HÌNH DATABASE
# =====================================================================
# Thay đổi thông tin kết nối phù hợp với cấu hình MySQL của bạn
DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/student_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency cung cấp DB Session cho mỗi request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =====================================================================
# 2. DEFINITION MODELS (SQLAlchemy ORM)
# =====================================================================
class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    major = Column(String(255), nullable=False)
    gpa = Column(Float, nullable=False)


# =====================================================================
# 3. DEFINITION SCHEMAS (Pydantic Validation)
# =====================================================================
class StudentBase(BaseModel):
    full_name: str
    email: str
    major: str
    gpa: float

class StudentCreate(StudentBase):
    pass

class StudentResponse(StudentBase):
    id: int

    class Config:
        from_attributes = True


# =====================================================================
# 4. TRUNG TÂM XỬ LÝ LOGIC (Service Layer)
# =====================================================================
class StudentService:
    @staticmethod
    def get_all(db: Session):
        return db.query(Student).all()

    @staticmethod
    def get_by_id(db: Session, student_id: int):
        return db.query(Student).filter(Student.id == student_id).first()

    @staticmethod
    def create(db: Session, student_data: StudentCreate):
        db_student = Student(
            full_name=student_data.full_name,
            email=student_data.email,
            major=student_data.major,
            gpa=student_data.gpa
        )
        db.add(db_student)
        db.commit()
        db.refresh(db_student)
        return db_student

    @staticmethod
    def update(db: Session, student_id: int, student_data: StudentCreate):
        db_student = db.query(Student).filter(Student.id == student_id).first()
        if db_student:
            db_student.full_name = student_data.full_name
            db_student.email = student_data.email
            db_student.major = student_data.major
            db_student.gpa = student_data.gpa
            db.commit()
            db.refresh(db_student)
        return db_student

    @staticmethod
    def delete(db: Session, student_id: int):
        db_student = db.query(Student).filter(Student.id == student_id).first()
        if db_student:
            db.delete(db_student)
            db.commit()
            return True
        return False


# =====================================================================
# 5. KHỞI TẠO FastAPI & ĐỊNH NGHĨA ENDPOINTS (Router)
# =====================================================================
# Tự động tạo bảng 'students' trong MySQL nếu chưa tồn tại
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Student Management API",
    description="Hệ thống quản lý sinh viên - Single File Version",
    version="1.0.0"
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Student Management API. Go to /docs for Swagger UI."}

# --- Các API Thao Tác Với Sinh Viên ---

@app.get("/students", response_model=List[StudentResponse], tags=["Students"])
def get_students(db: Session = Depends(get_db)):
    return StudentService.get_all(db)

@app.get("/students/{student_id}", response_model=StudentResponse, tags=["Students"])
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = StudentService.get_by_id(db, student_id)
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    return student

@app.post("/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED, tags=["Students"])
def create_student(student_data: StudentCreate, db: Session = Depends(get_db)):
    return StudentService.create(db, student_data)

@app.put("/students/{student_id}", response_model=StudentResponse, tags=["Students"])
def update_student(student_id: int, student_data: StudentCreate, db: Session = Depends(get_db)):
    student = StudentService.update(db, student_id, student_data)
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    return student

@app.delete("/students/{student_id}", tags=["Students"])
def delete_student(student_id: int, db: Session = Depends(get_db)):
    success = StudentService.delete(db, student_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    return {"message": "Student deleted successfully"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)