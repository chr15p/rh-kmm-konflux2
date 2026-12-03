import os
import sys
import json
import re

def get_version_mappings_dir(path=".", dirsep=".", subdirsep="."):
    all_versions = {}
    release_dir_re = re.compile(r"release-[0-9]+\.[0-9]+$")
    subdir_re = re.compile(r"release-[0-9]+\.[0-9]+\.[0-9]$")
    for directory in os.listdir(path):
        if release_dir_re.match(directory):
        #if directory[:8] == "release-":
            print(f"directory {directory}")
            version = directory[8:].replace(".",dirsep)
            all_versions.setdefault(version, [])

            for subdir in os.listdir(f"{path}/{directory}"):
                #print(f"subdir {subdir}")
                #breakpoint()
                if subdir_re.match(subdir):
                    print(f"match  {subdir}")
                #if subdir[:8] == "release-":
                    all_versions[version].append(subdir[8:].replace(".",subdirsep))

    return all_versions

def get_version_mappings(path=".", dirsep=".", subdirsep=".", filename="config/pullspec_config.json"):
    """
        read the data we need from config/pullspec_config.json 
        returns a dict[str,Any]
    """
    all_versions = {}
    try:
        with open(filename,"r") as config_fh:
            config_dict = json.load(config_fh)
        for v in  config_dict['prod'] + config_dict['stage']:
            y_stream = v.rsplit(".",1)[0]
            if all_versions.get(y_stream):
                all_versions[y_stream].append(v)
            else:
                all_versions[y_stream] = [v]
    except Exception as e:
        print(f"unable to read config file \"{filename}\": {e}", file=sys.stderr )
        all_versions = get_version_mappings_dir(path, dirsep, subdirsep)

    return all_versions


def get_versions_list(path="."):
    versions = [j for i in get_version_mappings().values() for j in i]
    versions.sort(key=lambda s: tuple(map(int, s.split('.'))))
    return versions

def get_next_version(curr_version: str, path:str=".") -> str:
    versions = get_versions_list(path)
    i = versions.index(curr_version)
    try:
        return versions[i+1]
    except IndexError:
        return versions[i]

def get_prev_version(curr_version: str, path:str=".") -> str:
    versions = get_versions_list(path)
    i = versions.index(curr_version)
    if i == 0:
        return versions[i]
    return versions[i-1]

def increment_version(version):
    xyz = version.split(".")
    xyz[-1]+=1
    return ".".join(xyz)
    #return f"{xyz[0]}.{xyz[1]}.{xyz[2]+1}"

if __name__ == "__main__":
    print(get_version_mappings())
    print(get_versions_list())
    print(get_next_version("2.5.1"))
    print(get_next_version("2.6.0"))
    print(get_prev_version("2.5.1"))
    #print(get_prev_version("2.0.0"))
