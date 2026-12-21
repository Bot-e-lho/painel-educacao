"""Lake dos arquivos brutos: pasta local por padrão, ou S3/MinIO se LAKE_S3_ENDPOINT estiver definido."""

from __future__ import annotations

import os
from pathlib import Path

from .config import RAIZ


class Lake:
    def __init__(self) -> None:
        self.endpoint = os.getenv("LAKE_S3_ENDPOINT")
        self.bucket = os.getenv("LAKE_BUCKET", "lake")
        self.pasta_local = RAIZ / "lake"
        self._s3 = None

        if self.endpoint:
            import boto3

            self._s3 = boto3.client(
                "s3",
                endpoint_url=self.endpoint,
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
            )
            self._criar_bucket_se_nao_existe()

    def _criar_bucket_se_nao_existe(self) -> None:
        from botocore.exceptions import ClientError

        try:
            self._s3.head_bucket(Bucket=self.bucket)
        except ClientError:
            self._s3.create_bucket(Bucket=self.bucket)

    @property
    def descricao(self) -> str:
        return f"s3://{self.bucket} ({self.endpoint})" if self._s3 else str(self.pasta_local)

    def salvar(self, chave: str, conteudo: bytes) -> None:
        if self._s3:
            self._s3.put_object(Bucket=self.bucket, Key=chave, Body=conteudo)
            return
        destino = self.pasta_local / chave
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)

    def ler(self, chave: str) -> bytes:
        if self._s3:
            return self._s3.get_object(Bucket=self.bucket, Key=chave)["Body"].read()
        return (self.pasta_local / chave).read_bytes()

    def listar(self, prefixo: str) -> list[str]:
        if self._s3:
            resp = self._s3.list_objects_v2(Bucket=self.bucket, Prefix=prefixo)
            return sorted(obj["Key"] for obj in resp.get("Contents", []))

        base = self.pasta_local / prefixo
        if not base.exists():
            return []
        # no windows o relative_to devolve "\", o S3 usa "/"
        return sorted(
            str(p.relative_to(self.pasta_local)).replace(os.sep, "/")
            for p in Path(base).rglob("*")
            if p.is_file()
        )
