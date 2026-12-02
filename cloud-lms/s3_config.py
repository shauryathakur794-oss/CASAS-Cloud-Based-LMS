import boto3

S3_BUCKET = "casas-lms-files-895770859046"
AWS_REGION = "ap-south-1"

s3_client = boto3.client(
    "s3",
    region_name=AWS_REGION
)

def upload_file(file, object_name):
    s3_client.upload_fileobj(
        file,
        S3_BUCKET,
        object_name
    )
    return f"s3://{S3_BUCKET}/{object_name}"

def generate_download_url(object_name):
    return s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": S3_BUCKET,
            "Key": object_name
        },
        ExpiresIn=300
    )
