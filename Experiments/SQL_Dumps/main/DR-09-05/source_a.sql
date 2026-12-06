CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-05-01', '1', 'Buyer 1', '15.00', 'PAID'),
('COM-05-01', '2', 'Buyer 1', '25.00', 'PAID'),
('COM-05-02', '1', 'Buyer 2', '25.00', 'PAID'),
('COM-05-02', '2', 'Buyer 2', '45.00', 'PAID'),
('COM-05-03', '1', 'Buyer 3', '35.00', 'PAID'),
('COM-05-03', '2', 'Buyer 3', '65.00', 'PAID'),
('COM-05-04', '1', 'Buyer 4', '45.00', 'PAID'),
('COM-05-04', '2', 'Buyer 4', '85.00', 'PAID'),
('COM-05-05', '1', 'Buyer 5', '55.00', 'PAID'),
('COM-05-05', '2', 'Buyer 5', '105.00', 'PAID');
