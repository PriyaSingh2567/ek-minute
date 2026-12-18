"""Everything Ek Minute runs on, as one stack.

Deploy:  cd infra && pip install -r requirements.txt && npx aws-cdk deploy
Remove:  npx aws-cdk destroy
"""
import aws_cdk as cdk
from aws_cdk import Duration, RemovalPolicy
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3
from constructs import Construct

MODEL_PROFILE = "apac.amazon.nova-lite-v1:0"
MODEL_NAME = "amazon.nova-lite-v1:0"


class EkMinuteStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Check records, deleted automatically after 30 days.
        table = dynamodb.Table(
            self,
            "Checks",
            partition_key=dynamodb.Attribute(name="pk", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="expires",
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Spoken replies, private, deleted after 7 days.
        media = s3.Bucket(
            self,
            "Media",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            lifecycle_rules=[s3.LifecycleRule(expiration=Duration.days(7))],
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        check_fn = lambda_.Function(
            self,
            "Check",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            handler="ekminute.handler.handler",
            code=lambda_.Code.from_asset("../src"),
            memory_size=512,
            timeout=Duration.seconds(30),
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": media.bucket_name,
                "EKMINUTE_MODEL_ID": MODEL_PROFILE,
                "USE_MODEL": "1",
            },
        )
        table.grant_write_data(check_fn)
        media.grant_read_write(check_fn)
        check_fn.add_to_role_policy(
            iam.PolicyStatement(actions=["polly:SynthesizeSpeech"], resources=["*"])
        )
        # The model is reached through a cross-region profile, so the function
        # needs both the profile and the model behind it.
        check_fn.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel"],
                resources=[
                    f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{MODEL_PROFILE}",
                    f"arn:aws:bedrock:*::foundation-model/{MODEL_NAME}",
                ],
            )
        )

        url = check_fn.add_function_url(auth_type=lambda_.FunctionUrlAuthType.NONE)
        cdk.CfnOutput(self, "LiveUrl", value=url.url)


app = cdk.App()
EkMinuteStack(app, "EkMinute", env=cdk.Environment(region="ap-south-1"))
app.synth()
