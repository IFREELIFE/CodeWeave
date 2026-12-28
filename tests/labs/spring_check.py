"""Run only explicitly versioned local dependencies, without Maven plugins or network resolution."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

GROUPS = {
    ("org.springframework.boot", "4.0.3"): "spring-boot spring-boot-autoconfigure spring-boot-web-server "
        "spring-boot-servlet spring-boot-tomcat spring-boot-webmvc spring-boot-http-converter",
    ("org.springframework", "7.0.5"): "spring-beans spring-context spring-expression spring-core "
        "spring-aop spring-web spring-webmvc",
    ("org.apache.tomcat.embed", "11.0.18"): "tomcat-embed-core tomcat-embed-el tomcat-embed-websocket",
    ("io.micrometer", "1.16.3"): "micrometer-commons micrometer-observation",
    ("jakarta.annotation", "3.0.0"): "jakarta.annotation-api",
    ("commons-logging", "1.3.5"): "commons-logging",
    ("org.jspecify", "1.0.0"): "jspecify",
}


def classpath():
    repository = Path.home() / ".m2/repository"
    jars = []
    for (group, version), artifacts in GROUPS.items():
        for artifact in artifacts.split():
            path = repository / group.replace(".", "/") / artifact / version / f"{artifact}-{version}.jar"
            if not path.is_file():
                raise ValueError(f"missing {artifact} {version}")
            jars.append(str(path))
    return jars


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java-home", type=Path, required=True)
    args = parser.parse_args()
    java = args.java_home.resolve() / "bin"
    jars = classpath()
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"PATH", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE", "LANG", "HOME", "WINDIR"}}
    with tempfile.TemporaryDirectory() as work:
        cp = os.pathsep.join([work, *jars])
        src = Path(__file__).with_name("StockSpring.java").resolve()
        subprocess.run([java / "javac", "-proc:none", "--release", "21", "-classpath", cp,
                        "-d", work, src], cwd=work, env=env, timeout=60, check=True)
        p = subprocess.run([java / "java", f"-Djava.io.tmpdir={work}", "-cp", cp, "sample.StockSpring"],
                           cwd=work, env=env, capture_output=True, timeout=60)
        if p.returncode or not p.stdout.strip().endswith(b"PASS Spring Boot 6 HTTP checks"):
            raise RuntimeError((p.stderr + p.stdout).decode("utf8", "replace")[-1700:])
        print("PASS Spring Boot 6 HTTP checks")


if __name__ == "__main__":
    main()
