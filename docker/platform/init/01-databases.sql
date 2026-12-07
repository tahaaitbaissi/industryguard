-- One database per service. The services own their schemas; no cross-database query.
CREATE DATABASE identitydb;
CREATE DATABASE assetdb;
CREATE DATABASE ingestiondb;
CREATE DATABASE inferencedb;

GRANT ALL PRIVILEGES ON DATABASE identitydb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE assetdb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE ingestiondb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE inferencedb TO industryguard;
