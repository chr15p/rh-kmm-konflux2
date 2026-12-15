#!/usr/bin/python
import yaml
import json
import argparse
from string import Template
import os
import re
import kmm_konflux.versions
import kmm_konflux.config


#def read_key_value_file(filename="config.conf"):
#    data = {}
#    with open(filename, "r") as file:
#        for line in file:
#            line = line.strip()
#            if line and "=" in line:
#                key, value = line.split("=", 1)
#                data[key.strip()] = value.strip()
#    return data

def read_pullspec_file(filename, repo=None):
    with open(filename, "r") as file:
        pullspec = file.readline().strip() 

    if repo != None:
        sha = pullspec.split("@")[1]
        pullspec = f"{repo}@{sha}"

    return pullspec

#REPLACE_VERSION="2.4.0"
#RELEASE_VERSION="2.4.1"

parser = argparse.ArgumentParser()

parser.add_argument('--csv', action='store', default="kernel-module-management/bundle/manifests/kernel-module-management.clusterserviceversion.yaml", help='csv template')
parser.add_argument('--out', action='store', default="kernel-module-management.clusterserviceversion.yaml", help='csv ouput')
parser.add_argument('--config', action='store', default="build_settings.conf", help='file containing version numbers')
parser.add_argument('--pullspecs', action='store', default="config/pullspec_config.json", help='file containing location of pullspecs')

opt = parser.parse_args()

CSV=opt.csv
outputfile=opt.out
#config=read_key_value_file(opt.config)
config = kmm_konflux.config.read_key_value_file(opt.config)


#REPLACE_VERSION=config.get('OLD_VERSION',"0.0.1")
RELEASE_VERSION=config.get('RELEASE',"9.9.9")
REPLACE_VERSION = kmm_konflux.versions.get_prev_version(RELEASE_VERSION)

try:
    with open(opt.pullspecs, "r") as file:
        #ps_config=yaml.safe_load(file)
        ps_config=json.load(file)
except Exception as e:
    print(f"unable to read config file \"{opt.pullspecs,}\": {e}")
    exit(1)
#except yaml.YAMLError as exc:
#    print(exc)
#    exit(1)

pullspecs={}
for k,v in ps_config.items():
    if isinstance(v, dict) and v.get("repo"):
        key = f"{k.upper().replace('-','_')}_IMAGE"
        pullspecs[key]= read_pullspec_file(f"./release-{config['VERSION']}/release-{config['RELEASE']}/{k}.yaml" , repo=v['repo'])

annotations={
    "certified": "true",
    "containerImage": pullspecs['OPERATOR_IMAGE'],
    "olm.skipRange": '>=0.0.0 <${RELEASE_VERSION}',
    "operators.openshift.io/valid-subscription": """["OpenShift Kubernetes Engine", "OpenShift Container Platform", "OpenShift Platform Plus"]""",
    "features.operators.openshift.io/disconnected": "true",
    "features.operators.openshift.io/fips-compliant": "true",
    "features.operators.openshift.io/proxy-aware": "false",
    "features.operators.openshift.io/cnf": "false",
    "features.operators.openshift.io/cni": "false",
    "features.operators.openshift.io/csi": "false",
    "features.operators.openshift.io/tls-profiles": "false",
    "features.operators.openshift.io/token-auth-aws": "false",

    "features.operators.openshift.io/token-auth-azure": "false",
    "features.operators.openshift.io/token-auth-gcp": "false",
    "operators.openshift.io/must-gather-image": pullspecs['MUST_GATHER_IMAGE'],
}

metadata ={
    "name": "${NAME}.v${RELEASE_VERSION}"
}

labels = {
    "operatorframework.io/arch.amd64": "supported",
    "operatorframework.io/arch.arm64": "supported",
    "operatorframework.io/arch.ppc64le": "supported",
    "operatorframework.io/os.linux": "supported",
}

spec = {
    "version": "${RELEASE_VERSION}",
    "provider": {"name": "Red Hat" , "url": "https://www.redhat.com"},
    "replaces": "${NAME}.v${REPLACE_VERSION}",
    "relatedImages": [
            {"name": "worker", "image": pullspecs['WORKER_IMAGE'] },
            {"name": "must-gather", "image": pullspecs['MUST_GATHER_IMAGE'] },
            {"name": "sign", "image": pullspecs['SIGNING_IMAGE'] },
            ],
}

labels_delete = {
    "app.kubernetes.io/component",
    "app.kubernetes.io/name",
    "app.kubernetes.io/part-of",
}

spec_delete = {
    "maturity",
}

#replacements = {
#    "quay.io/edge-infrastructure/kernel-module-management-worker:latest": pullspecs['WORKER_IMAGE'],
#    "quay.io/edge-infrastructure/kernel-module-management-signimage:latest": pullspecs['SIGNING_IMAGE'],
#    "quay.io/edge-infrastructure/kernel-module-management-operator:latest": pullspecs['OPERATOR_IMAGE'],
#    "quay.io/edge-infrastructure/kernel-module-management-must-gather:latest": pullspecs['MUST_GATHER_IMAGE'],
#    "quay.io/edge-infrastructure/kernel-module-management-webhook-server:latest": pullspecs['WEBHOOK_IMAGE'],
#    "quay.io/edge-infrastructure/kernel-module-management-operator-hub:latest": pullspecs['HUB_OPERATOR_IMAGE'],
#}
#
replacements = {
    "quay.io/edge-infrastructure/kernel-module-management-worker:.*": pullspecs['WORKER_IMAGE'],
    "quay.io/edge-infrastructure/kernel-module-management-signimage:.*": pullspecs['SIGNING_IMAGE'],
    "quay.io/edge-infrastructure/kernel-module-management-operator:.*": pullspecs['OPERATOR_IMAGE'],
    "quay.io/edge-infrastructure/kernel-module-management-must-gather:.*": pullspecs['MUST_GATHER_IMAGE'],
    "quay.io/edge-infrastructure/kernel-module-management-webhook-server:.*": pullspecs['WEBHOOK_IMAGE'],
    "quay.io/edge-infrastructure/kernel-module-management-operator-hub:.*": pullspecs['HUB_OPERATOR_IMAGE'],
}


with open(CSV, 'r') as file:
    data = file.read()

#data = data.replace("quay.io/edge-infrastructure/kernel-module-management-webhook-server:latest", "\"{{WEBHOOK_IMAGE}}\"")

for k, v in replacements.items():
    data = re.sub(k, v, data)
    #data = data.replace(k, v)

#with open(CSV) as stream:
#    try:
#        template=yaml.safe_load(stream)
#    except yaml.YAMLError as exc:
#        print(exc)

try:
    template=yaml.safe_load(data)
except yaml.YAMLError as exc:
    print(exc)


name=template['metadata']['name'].split(".",1)[0]

for k,v in annotations.items():
    print(f"add/update metadata.annotations.{k}")
    template['metadata']['annotations'][k]=v

for k,v in labels.items():
    print(f"add/update metadata.labels.{k}")
    template['metadata']['labels'][k]=v

for k,v in metadata.items():
    print(f"add/update metadata.{k}")
    template['metadata'][k]=v

for k,v in spec.items():
    print(f"add/update spec.{k}")
    template['spec'][k]=v

for i in spec_delete:
    print(f"delete spec.{i}")
    if template['spec'].get(i):
        del template['spec'][i]

s = Template(yaml.dump(template, width=1000))

subs = {
    "NAME": name,
    "REPLACE_VERSION": REPLACE_VERSION,
    "RELEASE_VERSION": RELEASE_VERSION,
#    "OPERATOR_IMAGE": "registry.redhat.io/kmm/kernel-module-management-rhel9-operator",
#    "HUB_OPERATOR_IMAGE": "registry.redhat.io/kmm/kernel-module-management-hub-rhel9-operator",
#    "MUST_GATHER_IMAGE": "registry.redhat.io/kmm/kernel-module-management-must-gather-rhel9",
#    "SIGNING_IMAGE": "registry.redhat.io/kmm/kernel-module-management-signing-rhel9",
#    "WEBHOOK_IMAGE": "registry.redhat.io/kmm/kernel-module-management-webhook-server-rhel9",
#    "WORKER_IMAGE": "registry.redhat.io/kmm/kernel-module-management-worker-rhel9",
}
#out = s.safe_substitute(REPLACE_VERSION="2.3.0", RELEASE_VERSION="2.4.0")
out = s.safe_substitute(**subs)


with open(outputfile, 'w') as file:
    file.write(out)
    #outputs = yaml.dump(template, file)


