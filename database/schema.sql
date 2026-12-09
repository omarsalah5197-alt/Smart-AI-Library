
CREATE TABLE IF NOT EXISTS Books (
    Book_ID INT NOT NULL AUTO_INCREMENT,
    Title VARCHAR(255) NOT NULL,
    Author VARCHAR(150) DEFAULT NULL,
    Category VARCHAR(100) DEFAULT NULL,
    Description TEXT,
    Available_Copies INT DEFAULT 0,
    PRIMARY KEY (Book_ID)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Students (
    Student_ID INT NOT NULL AUTO_INCREMENT,
    Name VARCHAR(100) NOT NULL,
    Department VARCHAR(100) DEFAULT NULL,
    Email VARCHAR(150) NOT NULL,
    Password VARCHAR(255) NOT NULL,
    Created_At TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    Is_Admin TINYINT(1) DEFAULT 0,
    PRIMARY KEY (Student_ID),
    UNIQUE KEY (Email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Members (
    Member_ID INT NOT NULL AUTO_INCREMENT,
    Full_Name VARCHAR(100) NOT NULL,
    Email VARCHAR(150) NOT NULL,
    Password VARCHAR(255) NOT NULL,
    Created_At TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Member_ID),
    UNIQUE KEY (Email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Borrowings (
    Borrowing_ID INT NOT NULL AUTO_INCREMENT,
    Student_ID INT NOT NULL,
    Book_ID INT NOT NULL,
    Borrow_Date DATE NOT NULL,
    Due_Date DATE NOT NULL,
    Return_Date DATE DEFAULT NULL,
    Status ENUM('Pending', 'Borrowed', 'Returned') DEFAULT 'Pending',
    PRIMARY KEY (Borrowing_ID),
    KEY (Student_ID),
    KEY (Book_ID),
    CONSTRAINT fk_borrowings_student
        FOREIGN KEY (Student_ID) REFERENCES Students(Student_ID),
    CONSTRAINT fk_borrowings_book
        FOREIGN KEY (Book_ID) REFERENCES Books(Book_ID)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Chat_History (
    Chat_ID INT NOT NULL AUTO_INCREMENT,
    Student_ID INT NOT NULL,
    User_Message TEXT NOT NULL,
    Assistant_Response TEXT NOT NULL,
    Created_At TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Chat_ID),
    KEY (Student_ID),
    CONSTRAINT fk_chat_student
        FOREIGN KEY (Student_ID) REFERENCES Students(Student_ID)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Favorites (
    Favorite_ID INT NOT NULL AUTO_INCREMENT,
    Student_ID INT NOT NULL,
    Book_ID INT NOT NULL,
    PRIMARY KEY (Favorite_ID),
    UNIQUE KEY (Student_ID, Book_ID),
    KEY (Book_ID),
    CONSTRAINT fk_favorites_student
        FOREIGN KEY (Student_ID) REFERENCES Students(Student_ID),
    CONSTRAINT fk_favorites_book
        FOREIGN KEY (Book_ID) REFERENCES Books(Book_ID)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS Reviews (
    Review_ID INT NOT NULL AUTO_INCREMENT,
    Student_ID INT NOT NULL,
    Book_ID INT NOT NULL,
    Rating INT NOT NULL,
    Review_Text TEXT,
    PRIMARY KEY (Review_ID),
    KEY (Student_ID),
    KEY (Book_ID),
    CONSTRAINT fk_reviews_student
        FOREIGN KEY (Student_ID) REFERENCES Students(Student_ID),
    CONSTRAINT fk_reviews_book
        FOREIGN KEY (Book_ID) REFERENCES Books(Book_ID),
    CONSTRAINT chk_review_rating CHECK (Rating BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
