#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Liga a proveniência final ao manifesto de perfil de busca, sem inventar parâmetro.

Um valor só é copiado quando o caminho do TSV recebido por --blast coincide com o
artefato registrado no manifesto. Campo vazio, schema não reconhecido ou caminhos
divergentes ficam ``não verificado``, com a origem escrita ao lado. Nenhum padrão
do roteador interno é gravado como valor efetivo desta busca externa.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

UNVERIFIED = "não verificado"
SCHEMA = "1.0"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bool_token(value: str) -> str | None:
    if value is None or value == "":
        return None
    token = str(value).strip().lower()
    if token in {"true", "1", "yes"}:
        return "true"
    if token in {"false", "0", "no"}:
        return "false"
    raise ValueError(f"observação deve ser true ou false, recebido {value!r}")


def _same_path(left: str, right: str) -> bool:
    if not left or not right:
        return False
    if left == right:
        return True
    try:
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return False


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _artifact_state(artifact: object) -> str:
    if not isinstance(artifact, dict):
        return "absent"
    path = _text(artifact.get("path"))
    if not path:
        return "absent"
    if artifact.get("present") is True:
        try:
            size = int(artifact.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        return "content" if size > 0 else "empty"
    return "missing"


def _arm(name: str, requested: str, executed: str, reason: str, origin: str) -> dict[str, str]:
    if requested == UNVERIFIED or executed == UNVERIFIED:
        state = UNVERIFIED
    elif executed == "true":
        state = "executed"
    elif requested == "false":
        state = "skipped"
    else:
        state = "requested"
    return {
        f"{name}_requested": requested,
        f"{name}_executed": executed,
        f"{name}_state": state,
        f"{name}_reason": reason,
        f"{name}_origin": origin,
    }


def _load_manifest(path: str) -> tuple[dict | None, str, str]:
    """Return (document, sha256 or '', reason if unusable)."""
    if not path:
        return None, "", "manifesto de perfil de busca ausente"
    file = Path(path)
    if not file.is_file():
        return None, "", "manifesto de perfil de busca ausente no caminho informado"
    try:
        raw = file.read_text(encoding="utf-8")
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        data = json.loads(raw)
    except (OSError, UnicodeError, ValueError):
        return None, "", "manifesto de perfil de busca ilegível; parâmetros não copiados"
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA:
        return None, digest, "schema do manifesto não reconhecido; parâmetros não copiados"
    profiles = data.get("profiles")
    if not isinstance(profiles, dict) or not isinstance(profiles.get("A"), dict):
        return None, digest, "manifesto sem profiles.A; parâmetros não copiados"
    return data, digest, ""


def _taxonomy(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    for key in ("taxonomy", "taxon", "organism"):
        text = _text(payload.get(key))
        if text and text.lower() not in {"null", "none"}:
            return text
    return ""


def _database_file(path: str) -> dict | None:
    if not path:
        return None
    file = Path(path)
    if not file.is_file():
        return None
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _short_arms(manifest: dict | None, observed: dict[str, str | None], load_reason: str) -> dict[str, str]:
    origin_missing = load_reason or "manifesto de perfil de busca ausente"
    if manifest is None:
        fields: dict[str, str] = {}
        for name, requested_key in (
            ("short_fragment_mode", "short_fragment_mode"),
            ("short_fragment_blast", "short_fragment_blast"),
        ):
            requested = observed.get(requested_key)
            if requested is None:
                fields.update(_arm(
                    name, UNVERIFIED, UNVERIFIED,
                    f"{origin_missing}; execução não verificada. Solicitação ausente não vira false.",
                    "ausente",
                ))
            elif requested == "false":
                fields.update(_arm(
                    name, "false", "false",
                    "fluxo 1.1 observou a flag desligada nesta execução; isso não é um padrão preenchido na ausência da flag",
                    "observado pelo fluxo 1.1",
                ))
            else:
                fields.update(_arm(
                    name, "true", UNVERIFIED,
                    "fluxo 1.1 observou a flag ligada, mas não há manifesto para ligar o artefato; solicitação não é execução",
                    "observado pelo fluxo 1.1; execução sem manifesto",
                ))
        return fields

    profile_c = manifest.get("profiles", {}).get("C")
    if not isinstance(profile_c, dict):
        return {
            **_arm("short_fragment_mode", UNVERIFIED, UNVERIFIED, "profiles.C ausente", "manifesto"),
            **_arm("short_fragment_blast", UNVERIFIED, UNVERIFIED, "profiles.C ausente", "manifesto"),
        }
    c_active = bool(profile_c.get("active"))
    artifacts = profile_c.get("artifacts") if isinstance(profile_c.get("artifacts"), dict) else {}
    query_state = _artifact_state(artifacts.get("query_fasta"))
    blast_state = _artifact_state(artifacts.get("blast_tsv"))
    observed_mode = observed.get("short_fragment_mode")
    observed_blast = observed.get("short_fragment_blast")
    if observed_mode is not None and observed_blast is not None:
        observed_active = observed_mode == "true" or observed_blast == "true"
        if observed_active != c_active:
            reason = "flag observada pelo fluxo e profiles.C.active divergem; execução não verificada"
            return {
                **_arm("short_fragment_mode", UNVERIFIED, UNVERIFIED, reason, "divergência fluxo/manifesto"),
                **_arm("short_fragment_blast", UNVERIFIED, UNVERIFIED, reason, "divergência fluxo/manifesto"),
            }
    mode_requested = observed_mode if observed_mode is not None else ("true" if c_active else "false")
    blast_requested = observed_blast if observed_blast is not None else ("true" if c_active else "false")
    # Sem observação separada, C.active não distingue modo e BLAST.
    if observed_mode is None and observed_blast is None and c_active:
        mode_requested = UNVERIFIED
        blast_requested = UNVERIFIED

    def _executed(requested: str, state: str, label: str) -> tuple[str, str, str]:
        if requested == UNVERIFIED:
            if state == "content":
                return "true", f"artefato de {label} com conteúdo no manifesto; a flag separada não foi informada", "manifesto profiles.C.artifacts"
            return UNVERIFIED, "perfil C ativo sem flag separada e sem artefato de conteúdo; execução não verificada", "manifesto profiles.C"
        if requested == "false":
            if state == "content":
                return UNVERIFIED, f"flag de {label} desligada, mas o manifesto tem artefato com conteúdo", "divergência fluxo/manifesto"
            return "false", f"{label} não solicitado nesta execução", "fluxo e manifesto concordam" if observed_mode is not None or observed_blast is not None else "manifesto profiles.C.active=false"
        if state == "content":
            return "true", f"artefato de {label} com conteúdo ligado ao manifesto", "manifesto profiles.C.artifacts"
        if state == "empty":
            return UNVERIFIED, f"artefato de {label} existe com tamanho 0; não distingue busca sem hit de arquivo apenas criado", "manifesto profiles.C.artifacts"
        return "false", f"{label} solicitado e o manifesto não registra artefato", "manifesto profiles.C.artifacts"

    mode_executed, mode_reason, mode_origin = _executed(mode_requested, query_state, "modo de fragmento curto")
    blast_executed, blast_reason, blast_origin = _executed(blast_requested, blast_state, "BLAST curto")
    if not c_active and observed_mode is None and query_state != "content" and blast_state != "content":
        mode_requested, mode_executed = "false", "false"
        blast_requested, blast_executed = "false", "false"
        mode_reason = blast_reason = "perfil C inativo no manifesto; a política declarada não é execução do braço curto"
        mode_origin = blast_origin = "manifesto profiles.C.active=false"
    return {
        **_arm("short_fragment_mode", mode_requested, mode_executed, mode_reason, mode_origin),
        **_arm("short_fragment_blast", blast_requested, blast_executed, blast_reason, blast_origin),
    }


def _rescue(observed: dict[str, str | None]) -> dict[str, str]:
    requested = observed.get("rescue_requested")
    executed = observed.get("rescue_executed")
    reason = observed.get("rescue_reason") or ""
    if requested is None and executed is None:
        return _arm(
            "read_rescue", UNVERIFIED, UNVERIFIED,
            "o manifesto de perfil não registra resgate de reads e o fluxo não informou observação",
            "ausente",
        )
    if requested is None or executed is None:
        return _arm(
            "read_rescue", requested or UNVERIFIED, executed or UNVERIFIED,
            "observação de resgate incompleta; o campo ausente não foi preenchido com false",
            "observação parcial do fluxo 1.1",
        )
    return _arm(
        "read_rescue", requested, executed,
        reason or "observação do fluxo 1.1 sobre o resgate desta execução",
        "observado pelo fluxo 1.1",
    )


def _summary_executed(*values: str) -> str:
    if any(item == "true" for item in values):
        return "true"
    if any(item == UNVERIFIED for item in values):
        return UNVERIFIED
    return "false"


def reconcile(
    *,
    manifest_path: str = "",
    database_manifest_path: str = "",
    blast_specs: list[tuple[str, str]] | None = None,
    observed: dict[str, str | None] | None = None,
) -> dict[str, str]:
    observed = observed or {}
    specs = list(blast_specs or [])
    manifest, digest, load_reason = _load_manifest(manifest_path)
    fields: dict[str, str] = {
        "blast_execution_locus": "external_tsv",
        "blast_router_executed": "false",
        "blast_search_complete": "false",
        "blast_search_complete_meaning": (
            "false significa que o roteador interno do Evidence não executou esta busca. "
            "Não significa que uma busca externa tenha deixado de ocorrer. "
            "Leia blast_external_search_provenance e blast_external_search_provenance_reason."
        ),
        "blast_parameter_source": "external_input_unverified",
        "blast_external_search_provenance": "unverified",
        "blast_external_search_provenance_reason": load_reason or "ligação com o manifesto não fechada",
        "search_profile_manifest_sha256": digest or UNVERIFIED,
        "search_profile_manifest_sha256_origin": (
            "sha256 do arquivo de manifesto lido" if digest else "arquivo de manifesto não hasheado"
        ),
        "candidate_recovery_policy_role": "politica_declarada",
        "candidate_recovery_policy_note": (
            "O nome fragment_recovery_20_100_v1, quando gravado, é o identificador da política declarada. "
            "Não afirma que o modo de fragmento curto, o BLAST curto ou o resgate tenham executado. "
            "Leia short_fragment_mode_*, short_fragment_blast_* e read_rescue_*."
        ),
    }
    unverified_parameters = {
        "blast_task": "task da busca externa",
        "blastn_word_size": "word_size da busca de contigs",
        "blast_evalue": "evalue da busca de contigs",
        "blast_database": "banco da busca externa",
        "blast_database_generation_id": "geração do banco",
        "blast_database_source_fasta_sha256": "sha256 do FASTA fonte do banco",
        "blast_database_manifest_sha256": "sha256 do manifesto de geração",
        "blast_database_taxonomy": "taxonomia do banco",
        "blast_database_accession_version": "accession.version do banco",
        "blast_database_sequence_count": "contagem de sequências do banco",
        "blastn_reward": "reward da busca de contigs",
        "blastn_penalty": "penalty da busca de contigs",
        "blastn_short_word_size": "word_size do BLAST curto",
        "blastn_short_reward": "reward do BLAST curto",
        "blastn_short_penalty": "penalty do BLAST curto",
        "blast_gapopen": "gapopen",
        "blast_gapextend": "gapextend",
        "blast_max_target_seqs": "max_target_seqs",
    }
    for key, label in unverified_parameters.items():
        fields[key] = UNVERIFIED
        fields[f"{key}_origin"] = f"{label}: não verificado; padrão do código não foi copiado"

    if manifest is not None:
        profile_a = manifest["profiles"]["A"]
        artifacts = profile_a.get("artifacts") if isinstance(profile_a.get("artifacts"), dict) else {}
        blast_artifact = artifacts.get("blast_tsv") if isinstance(artifacts.get("blast_tsv"), dict) else {}
        artifact_path = _text(blast_artifact.get("path"))
        matched_path = next((spec_path for _task, spec_path in specs if _same_path(artifact_path, spec_path)), "")
        search = profile_a.get("search") if isinstance(profile_a.get("search"), dict) else {}
        task, word, evalue = _text(search.get("task")), _text(search.get("word_size")), _text(search.get("evalue"))
        size_manifest = blast_artifact.get("size")
        hash_manifest = _text(blast_artifact.get("sha256"))
        size_observed = ""
        hash_observed = ""
        if matched_path and Path(matched_path).is_file():
            size_observed = str(Path(matched_path).stat().st_size)
            hash_observed = _sha256(Path(matched_path))
        fields["blast_tsv_size_manifest"] = "" if size_manifest is None else str(size_manifest)
        fields["blast_tsv_size_observed"] = size_observed or UNVERIFIED
        fields["blast_tsv_sha256_manifest"] = hash_manifest or UNVERIFIED
        fields["blast_tsv_sha256_observed"] = hash_observed or UNVERIFIED
        size_ok = size_observed != "" and str(size_manifest) == size_observed
        hash_ok = bool(hash_manifest) and hash_manifest == hash_observed
        fully_linked = bool(matched_path) and size_ok and hash_ok and bool(task and word and evalue)
        if fully_linked:
            fields["blast_parameter_source"] = "external_manifest_path_size_sha256"
            fields["blast_external_search_provenance"] = "verified_path_size_sha256"
            fields["blast_external_search_provenance_reason"] = (
                "caminho, tamanho e SHA-256 do TSV coincidem com profiles.A.artifacts.blast_tsv"
            )
            fields["blast_task"] = task
            fields["blast_task_origin"] = "manifesto profiles.A.search.task após conferência de caminho, tamanho e SHA-256"
            fields["blastn_word_size"] = word
            fields["blastn_word_size_origin"] = "manifesto profiles.A.search.word_size após conferência de caminho, tamanho e SHA-256"
            fields["blast_evalue"] = evalue
            fields["blast_evalue_origin"] = "manifesto profiles.A.search.evalue após conferência de caminho, tamanho e SHA-256"
            database = profile_a.get("database") if isinstance(profile_a.get("database"), dict) else {}
            declared_manifest = ""
            manifest_entry = database.get("manifest")
            if isinstance(manifest_entry, dict):
                declared_manifest = _text(manifest_entry.get("path"))
            blast_db = _text(database.get("blast_db"))
            if database_manifest_path and declared_manifest and _same_path(database_manifest_path, declared_manifest):
                db_file = _database_file(database_manifest_path)
                if db_file is None:
                    fields["blast_database"] = UNVERIFIED
                    fields["blast_database_origin"] = "caminhos de manifesto coincidem, mas o arquivo de geração não pôde ser lido"
                else:
                    if blast_db:
                        fields["blast_database"] = blast_db
                        fields["blast_database_origin"] = "profiles.A.database.blast_db com manifesto de geração no mesmo caminho"
                    generation = _text(db_file.get("generation_id"))
                    if generation:
                        fields["blast_database_generation_id"] = generation
                        fields["blast_database_generation_id_origin"] = "generation_id lido do manifesto de geração ligado"
                    source = db_file.get("source_fasta")
                    source_hash = _text(source.get("sha256")) if isinstance(source, dict) else ""
                    if source_hash:
                        fields["blast_database_source_fasta_sha256"] = source_hash
                        fields["blast_database_source_fasta_sha256_origin"] = "source_fasta.sha256 lido do manifesto de geração ligado"
                    taxonomy = _taxonomy(db_file) or _taxonomy(database)
                    if taxonomy:
                        fields["blast_database_taxonomy"] = taxonomy
                        fields["blast_database_taxonomy_origin"] = "campo de taxonomia presente no manifesto ligado"
                    else:
                        fields["blast_database_taxonomy_origin"] = "manifesto ligado não traz taxonomia; valor não inferido"
                    accession = ""
                    for key in ("accession_version", "accession.version", "accession"):
                        accession = _text(db_file.get(key))
                        if accession:
                            break
                    if not accession and isinstance(source, dict):
                        for key in ("accession_version", "accession.version", "accession"):
                            accession = _text(source.get(key))
                            if accession:
                                break
                    if accession:
                        fields["blast_database_accession_version"] = accession
                        fields["blast_database_accession_version_origin"] = "campo de accession.version já presente no manifesto de geração ligado"
                    else:
                        fields["blast_database_accession_version"] = UNVERIFIED
                        fields["blast_database_accession_version_origin"] = "manifesto de geração ligado não traz accession.version; valor não inferido do FASTA"
                    fields["blast_database_manifest_sha256"] = _sha256(Path(database_manifest_path))
                    fields["blast_database_manifest_sha256_origin"] = "sha256 do manifesto de geração ligado"
            elif database_manifest_path or declared_manifest:
                fields["blast_database_origin"] = (
                    "caminho do manifesto de geração informado ao Evidence não coincide com profiles.A.database.manifest; banco não copiado"
                )
            else:
                fields["blast_database_origin"] = "TSV conferido por caminho, tamanho e SHA-256, mas nenhum manifesto de geração foi informado para fechar o banco"
        elif matched_path:
            fields["blast_external_search_provenance"] = "path_matched_unverified"
            fields["blast_external_search_provenance_reason"] = (
                "o caminho do TSV coincide, mas tamanho ou SHA-256 não confere com o manifesto, "
                "ou o manifesto não traz SHA-256; parâmetros não foram copiados"
            )
            fields["blast_parameter_source"] = "external_input_unverified"
        else:
            reason = "nenhum TSV em --blast coincide com profiles.A.artifacts.blast_tsv"
            fields["blast_external_search_provenance_reason"] = reason
            for key in ("blast_task", "blastn_word_size", "blast_evalue", "blast_database"):
                fields[f"{key}_origin"] = reason

    fields.update(_short_arms(manifest, observed, load_reason))
    if manifest is not None and fields.get("short_fragment_blast_executed") == "true":
        profile_c = manifest.get("profiles", {}).get("C")
        search_c = profile_c.get("search") if isinstance(profile_c, dict) and isinstance(profile_c.get("search"), dict) else {}
        short_word = _text(search_c.get("word_size"))
        if short_word:
            fields["blastn_short_word_size"] = short_word
            fields["blastn_short_word_size_origin"] = "profiles.C.search.word_size com artefato de BLAST curto de conteúdo"
        else:
            fields["blastn_short_word_size_origin"] = "BLAST curto com conteúdo, mas word_size vazio no manifesto; padrão não copiado"
    elif fields.get("short_fragment_blast_executed") != "true":
        fields["blastn_short_word_size_origin"] = (
            "BLAST curto não verificado como executado; word_size do perfil ou do roteador não foi copiado"
        )
    fields.update(_rescue(observed))
    fields["short_arm_executed"] = _summary_executed(
        fields["short_fragment_mode_executed"],
        fields["short_fragment_blast_executed"],
        fields["read_rescue_executed"],
    )
    # Código de origem é convenção deste projeto. Valor ligado ao manifesto
    # não revela DEFAULT, USER ou PRESET; o código fica EXTERNAL_UNVERIFIED.
    # ADVISOR_RECOMMENDED existe na convenção e não é emitido.
    for key in (
        "blast_task", "blastn_word_size", "blast_evalue", "blast_database",
        "blast_database_generation_id", "blast_database_source_fasta_sha256",
        "blast_database_manifest_sha256", "blast_database_taxonomy",
        "blast_database_accession_version", "blast_database_sequence_count",
        "blastn_reward", "blastn_penalty", "blastn_short_word_size",
        "blastn_short_reward", "blastn_short_penalty", "blast_gapopen",
        "blast_gapextend", "blast_max_target_seqs",
    ):
        fields[f"{key}_origin_code"] = "EXTERNAL_UNVERIFIED"
    fields["parameter_origin_convention"] = "convencao_do_projeto_sem_norma_externa"
    fields["parameter_origin_code_note"] = (
        "Códigos previstos: DEFAULT, USER, PRESET, EXTERNAL_UNVERIFIED. "
        "ADVISOR_RECOMMENDED está reservado e não é emitido. "
        "Nenhuma norma externa prescreve este campo. "
        "EXTERNAL_UNVERIFIED aqui também cobre valor lido de um manifesto quando o manifesto não diz se a escolha foi padrão, do usuário ou de um preset."
    )
    fields["software_version_field"] = "ver provenance.software_version"
    fields["source_commit_field"] = "ver provenance.source_commit"
    return fields


def _specs(items: list[str]) -> list[tuple[str, str]]:
    specs = []
    for item in items:
        if "=" not in item:
            raise ValueError(f"--blast deve ser TASK=CAMINHO, recebido {item!r}")
        task, path = item.split("=", 1)
        specs.append((task, path))
    return specs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--search-profile-manifest", default="")
    parser.add_argument("--database-manifest", default="")
    parser.add_argument("--blast", action="append", default=[])
    parser.add_argument("--observed-short-fragment-mode", default="")
    parser.add_argument("--observed-short-fragment-blast", default="")
    parser.add_argument("--observed-rescue-requested", default="")
    parser.add_argument("--observed-rescue-executed", default="")
    parser.add_argument("--observed-rescue-reason", default="")
    args = parser.parse_args()
    observed = {
        "short_fragment_mode": _bool_token(args.observed_short_fragment_mode),
        "short_fragment_blast": _bool_token(args.observed_short_fragment_blast),
        "rescue_requested": _bool_token(args.observed_rescue_requested),
        "rescue_executed": _bool_token(args.observed_rescue_executed),
        "rescue_reason": args.observed_rescue_reason or None,
    }
    payload = reconcile(
        manifest_path=args.search_profile_manifest,
        database_manifest_path=args.database_manifest,
        blast_specs=_specs(args.blast),
        observed=observed,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(f"{out.name}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(out)


if __name__ == "__main__":
    main()
