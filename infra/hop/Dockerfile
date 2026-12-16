# O Hop dentro da imagem do Spark: o workflow chama `python -m plataforma.camadas`, que precisa do
# backend, do Java e do PySpark no mesmo lugar. `spark` é essa imagem, passada pelo compose.
FROM spark
COPY --from=apache/hop:2.20.0 /opt/hop /opt/hop
COPY projeto /hop
RUN cd /opt/hop && ./hop-conf.sh --project-create --project=mtprev --project-home=/hop
ENTRYPOINT ["/opt/hop/hop-run.sh", "--project=mtprev", "--runconfig=local", "--level=BASIC", "--file=/hop/carga.hwf"]
