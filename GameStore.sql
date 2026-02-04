CREATE DATABASE GameStore;
GO
USE GameStore;
Go

CREATE TABLE Users (
    UserID INT PRIMARY KEY IDENTITY(1,1),
    Username VARCHAR(100) NOT NULL,
    Email VARCHAR(100) UNIQUE NOT NULL,
    PasswordHash VARCHAR(255) NOT NULL,
    Role VARCHAR(20) CHECK (Role IN ('Customer', 'Admin')) NOT NULL
);

CREATE TABLE Games (
    GameID INT PRIMARY KEY IDENTITY(1,1),
    Title VARCHAR(100) NOT NULL,
    Description TEXT,
    Price DECIMAL(10,2) NOT NULL,
    Genre VARCHAR(50),
    Platform VARCHAR(50)
);

CREATE TABLE Inventory (
    GameID INT PRIMARY KEY,
    StockQuantity INT NOT NULL,
    FOREIGN KEY (GameID) REFERENCES Games(GameID)
);

CREATE TABLE Orders (
    OrderID INT PRIMARY KEY IDENTITY(1,1),
    UserID INT NOT NULL,
    OrderDate DATETIME DEFAULT GETDATE(),
    TotalAmount DECIMAL(10,2),
    Status VARCHAR(20) DEFAULT 'Processing',
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
);

CREATE TABLE OrderDetails (
    OrderDetailID INT PRIMARY KEY IDENTITY(1,1),
    OrderID INT NOT NULL,
    GameID INT NOT NULL,
    Quantity INT NOT NULL,
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
    FOREIGN KEY (GameID) REFERENCES Games(GameID)
);

CREATE TABLE Payments (
    PaymentID INT PRIMARY KEY IDENTITY(1,1),
    OrderID INT NOT NULL,
    PaymentDate DATETIME DEFAULT GETDATE(),
    PaymentStatus VARCHAR(50),
    PaymentMethod VARCHAR(50),
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID)
);

INSERT INTO Users (Username, Email, PasswordHash, Role) VALUES
('umar123', 'umar@example.com', 'hashedpassword1', 'Customer'),
('bajwa_admin', 'bajwa@admin.com', 'hashedpassword2', 'Admin'),
('anas88', 'anas@example.com', 'hashedpassword3', 'Customer');


INSERT INTO Games (Title, Description, Price, Genre, Platform) VALUES
('Call of Duty', 'First-person shooter', 4500.00, 'Shooter', 'PC'),
('Minecraft', 'Creative sandbox game', 3000.00, 'Sandbox', 'PC, Console'),
('FIFA 23', 'Football simulation', 4000.00, 'Sports', 'Console'),
('Assassin''s Creed', 'Action-adventure game', 3800.00, 'Adventure', 'PC, Console');

INSERT INTO Inventory (GameID, StockQuantity) VALUES
(1, 10),  -- Call of Duty
(2, 15),  -- Minecraft
(3, 5),   -- FIFA 23
(4, 8);   -- Assassin's Creed

INSERT INTO Orders (UserID, OrderDate, Status) VALUES
(1, GETDATE(), 'Completed'),
(2, GETDATE(), 'Pending');

INSERT INTO OrderDetails (OrderID, GameID, Quantity) VALUES
(1, 1, 1),
(1, 2, 2),
(2, 3, 1);

INSERT INTO Payments (OrderID, PaymentDate, PaymentStatus, PaymentMethod) VALUES
(1, GETDATE(), 'Success', 'Credit Card'),
(2, GETDATE(), 'Pending', 'PayPal');

-- Drop the view if it already exists
IF OBJECT_ID('vw_OrderSummary', 'V') IS NOT NULL
    DROP VIEW vw_OrderSummary;
GO

-- Create the view
CREATE VIEW vw_OrderSummary AS
SELECT 
    o.OrderID,
    u.Username,
    o.OrderDate,
    g.Title,
    od.Quantity,
    g.Price,
    (od.Quantity * g.Price) AS Subtotal
FROM Orders o
JOIN Users u ON o.UserID = u.UserID
JOIN OrderDetails od ON o.OrderID = od.OrderID
JOIN Games g ON od.GameID = g.GameID;
GO

-- Create the index on Orders(UserID)
CREATE INDEX idx_UserID ON Orders(UserID);




-- Update the existing trigger to ensure correct column names (though they are already correct)
CREATE TRIGGER trg_UpdateInventory
ON OrderDetails
AFTER INSERT
AS
BEGIN
    UPDATE Inventory
    SET StockQuantity = StockQuantity - i.Quantity
    FROM Inventory inv
    JOIN inserted i ON inv.GameID = i.GameID;
END;
select * from Orders;


-- Add more diverse games
INSERT INTO Games (Title, Description, Price, Genre, Platform) VALUES
('Hades', 'Roguelike dungeon crawler with Greek mythology themes', 2500.00, 'Roguelike', 'PC, Console'),
('Hollow Knight', 'Metroidvania action-adventure game with hand-drawn art', 1800.00, 'Metroidvania', 'PC, Console'),
('Celeste', 'Precision platformer with a touching story about mental health', 1500.00, 'Platformer', 'PC, Console'),
('Disco Elysium', 'Narrative-driven RPG with unique dialogue system', 3200.00, 'RPG', 'PC, Console'),
('Civilization VI', 'Turn-based strategy game focused on building an empire', 3500.00, 'Strategy', 'PC, Console'),
('Rocket League', 'Vehicular soccer game with rocket-powered cars', 2000.00, 'Sports', 'PC, Console'),
('Dead by Daylight', 'Asymmetric survival horror game', 2200.00, 'Horror', 'PC, Console'),
('Fall Guys', 'Battle royale platform game with colorful characters', 1900.00, 'Party', 'PC, Console'),
('Terraria', '2D sandbox adventure game with crafting and building', 1000.00, 'Sandbox', 'PC, Console, Mobile'),
('Genshin Impact', 'Open-world action RPG with gacha mechanics', 0.00, 'RPG', 'PC, Console, Mobile'),
('Apex Legends', 'Free-to-play battle royale hero shooter', 0.00, 'Battle Royale', 'PC, Console'),
('Sea of Thieves', 'Pirate-themed action-adventure cooperative multiplayer game', 3900.00, 'Adventure', 'PC, Console'),
('No Man''s Sky', 'Space exploration survival game with procedurally generated planets', 3600.00, 'Exploration', 'PC, Console'),
('Destiny 2', 'Free-to-play online-only multiplayer first-person shooter', 0.00, 'Shooter', 'PC, Console'),
('Monster Hunter: World', 'Action RPG focused on hunting large monsters', 3800.00, 'RPG', 'PC, Console');

-- Add inventory for these games
INSERT INTO Inventory (GameID, StockQuantity)
SELECT GameID, 
       CASE 
           WHEN Price = 0.00 THEN 999 -- Digital/Free games have high stock
           ELSE FLOOR(RAND() * 50) + 10 -- Random stock between 10 and 59 for paid games
       END
FROM Games 
WHERE Title IN (
    'Hades',
    'Hollow Knight',
    'Celeste',
    'Disco Elysium',
    'Civilization VI',
    'Rocket League',
    'Dead by Daylight',
    'Fall Guys',
    'Terraria',
    'Genshin Impact',
    'Apex Legends',
    'Sea of Thieves',
    'No Man''s Sky',
    'Destiny 2',
    'Monster Hunter: World'
);

-- Add classic games
INSERT INTO Games (Title, Description, Price, Genre, Platform) VALUES
('The Elder Scrolls V: Skyrim', 'Open-world fantasy RPG with dragons', 2500.00, 'RPG', 'PC, Console'),
('Portal 2', 'First-person puzzle-platform game with a compelling story', 1500.00, 'Puzzle', 'PC, Console'),
('Half-Life 2', 'First-person shooter with physics-based puzzles', 1000.00, 'Shooter', 'PC'),
('BioShock', 'First-person shooter with horror elements set in an underwater city', 1800.00, 'Shooter', 'PC, Console'),
('Dark Souls III', 'Action RPG known for its difficulty', 3000.00, 'RPG', 'PC, Console'),
('Mass Effect Legendary Edition', 'Sci-fi RPG trilogy remastered', 4500.00, 'RPG', 'PC, Console'),
('Fallout: New Vegas', 'Post-apocalyptic RPG set in the Mojave Desert', 1500.00, 'RPG', 'PC, Console'),
('Super Mario Odyssey', '3D platformer featuring Mario', 4500.00, 'Platformer', 'Console'),
('The Last of Us Part II', 'Action-adventure survival horror game', 4800.00, 'Action', 'Console'),
('Bloodborne', 'Action RPG with Gothic horror themes', 3500.00, 'RPG', 'Console');

-- Add inventory for these games
INSERT INTO Inventory (GameID, StockQuantity)
SELECT GameID, FLOOR(RAND() * 30) + 5 -- Random stock between 5 and 34 for classic games
FROM Games 
WHERE Title IN (
    'The Elder Scrolls V: Skyrim',
    'Portal 2',
    'Half-Life 2',
    'BioShock',
    'Dark Souls III',
    'Mass Effect Legendary Edition',
    'Fallout: New Vegas',
    'Super Mario Odyssey',
    'The Last of Us Part II',
    'Bloodborne'
);
select * from Users;
