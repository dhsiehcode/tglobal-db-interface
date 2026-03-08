# db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Products, ProductCategories, ProductProducer, ProductVersion, ChannelPublications
from google.cloud.sql.connector import Connector
from google.cloud import storage
import requests
import os 
'''
Accesing GCP bucket from here

run: gcloud auth application-default login

token: 4/0AfrIepA5jtuFCp_JEo9NK0DGfTvJP6ehoAThUJUps_ieOt7S54fmOJ7z3JXIFbZH0ito2A
'''




## The endpoint with the scanner
scanner_endpoint = "" ## fill in scanner endpoint

def get_session():
        INSTANCE_CONNECTION_NAME = "" ## fill in connection name
        connector = Connector()
        def getconn():
            # The connector uses the Instance Name to find the server securely
            conn = connector.connect(
                INSTANCE_CONNECTION_NAME, 
                "pg8000",
                user='', ## fill in the user
                password='',  ## fill in the password for the user
                db='tglobal_products_all'
            )
            return conn

        engine = create_engine("postgresql+pg8000://", 
            creator = getconn, 
            echo=True)
        SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
        return SessionLocal()


## The method sends the read PDF file from gcp bucket to scanner API 
def send_blob_to_api(bucket, blob_name, api_url):

    ## get file in GCS
    blob = bucket.blob(blob_name)

    # Use a context manager to open the blob as a readable stream
    with blob.open("rb") as f:
        # Send to API using 'files' (Multipart/form-data)
        # 'file' is the key the API expects; change as needed
        files = {'pdf': (blob_name, f, blob.content_type)}
        
        print(f"Sending {blob_name} to {api_url}...")
        response = requests.post(api_url, files=files)
        
    print(f"Status Code: {response.status_code}")
    return response.json()

## adds a product with the given pdf in the given bucket to DB. parses using the given api url. 
def add_entry(bucket, blob_name, api_url):

    product_json = send_blob_to_api(bucket, blob_name, api_url)

    if product_json["success"]: ## proceed if extraction is successful 

        ## extract as much product info as possible
        data = product_json["extracted_data"]["data"]
        
        ## TODO find reliable way to find applications
        applications = data["applications"].strip().split(",") ## get applications
        features = data["features"].strip().split("\n") ## get features, but this method is not reliable
        description = applications + features ## descrption right now is applications + features
 
        ## reads in product name an category and replace line breaks
        model_id = data["product_name"].strip().replace("\n", " ")
        product_category = data["product_category"].strip().replace("\n", " ")
        vendor_name = data["vendor_name"].strip().replace("\n", " ")

        ## read in the compliance info 
        if "rohs_compliant" in data:
            rohs_compliant = True
        else:
            rohs_compliant = False

        if "reach_compliant" in data:
            reach_compliant = True
        else:
            reach_compliant = False

        if "ul_comparable" in data:
            ul_comparable = True
        else:
            ul_comparable = False



        #'reach_compliant': 'REACH Compliant', 'rohs_compliant': 'RoHS Compliant', 'ul_comparable': 'UL Comparable'
        
        with SessionLocal() as session:
            # Find the ID for the product catgory
            category_stmt = select(ProductCategories).where(ProductCategories.category_name == product_category)
            rows = session.execute(category_stmt).all()

            if len(rows) == 0:
                ## create product category
                created_category = ProductCategories(category_name=product_category)
                session.add(created_category)
                session.flush()
                session.refresh(created_category)
                category_id = created_category.category_id
            else:
                ids = [row.id for row in rows]
                category_id = ids[0]


        # Find the ID for the product producer
            producer_stmt = select(ProductCategories).where(ProductCategories.category_name == product_category)
            rows = session.execute(producer_stmt).all()

            if len(rows) == 0:
                ## create product producer
                created_producer = ProductProducer(producer_string=vendor_name)
                session.add(created_producer)
                session.flush()
                session.refresh(created_producer)
                producer_id = created_producer.producer_id
            else:
                ids = [row.id for row in rows]
                producer_id = ids[0]    

        # Find if another version exists

            version_stmt = select(ProductVersion).where(ProductVersion.model_id == model_id)
            rows = session.execute(version_stmt).all()

            ## find the latest verison id or create one
            if len(rows) == 0:
                lastest_version_id = 1
            else:
                ids = [row.id for row in rows]
                lastest_version_id = sorted(ids, reverse=True)[0] + 1
            
            ## create a new entry for this instance
            created_version = ProductVersion(
                model_id=model_id, 
                version_number=lastest_version_id,
                snapshot_data = data
            )
            session.add(created_version)
            session.flush()
            session.refresh(created_version)
            current_version_id = created_version.version_id
        
        ## get an array of properties
        property_arr = data["property"]
        properties = []

        for property in property_arr:
            properties.append(property["properties"])


        created_product = Products(
            category_id=category_id,
            producer_id=producer_id,
            model_id=product_name,
            description=description,
            attributes=properties,
            pdf_url = os.path.join(bucket, blob_name),
            rohs_compliant = rohs_compliant,
            reach_compliant = reach_compliant,
            ul_comparable = ul_comparable,
            current_version = current_version_id
        )


        ## create entry for channel_product_vosibility
        created_channel = ChannelProductVisibility(
            channel_id = [],
            producer_id = created_product.product_id,
            visible_version_id = current_version_id, ##set visible version to currently created one
        )



        session.commit()
    else:
        print("failed on product file " + blob_name)
    

## iterate over all files in a given bucket, parse them with the endpoint and write them to the DB
def add_all_in_bucket(bucket_name):
    """Lists all the blobs in the bucket."""
    # Cloud Shell automatically uses your active account credentials
    storage_client = storage.Client()
    
    # Retrieve the bucket
    bucket = storage_client.get_bucket(bucket_name)

    # List the objects
    blobs = bucket.list_blobs()

    print(f"Files in bucket {bucket_name}:")
    for blob in blobs:
            add_entry(bucket, blob.name, scanner_endpoint)




if __name__ == "__main__":
    # Initialize GCS client
    storage_client = storage.Client()
    bucket = storage_client.bucket("thermal_interface_material")





