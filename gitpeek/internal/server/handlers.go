package server

import (
	"encoding/json"
	"net/http"

	"gitpeek/internal/git"
)

type handler struct {
	repoDir string
}

func (h *handler) handleDiff(w http.ResponseWriter, r *http.Request) {
	mode := r.URL.Query().Get("mode")
	if mode == "" {
		mode = "uncommitted"
	}
	ref := r.URL.Query().Get("ref")

	result, err := git.GetDiff(h.repoDir, mode, ref)
	if err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}

	writeJSON(w, result)
}

func (h *handler) handleBranches(w http.ResponseWriter, r *http.Request) {
	branches, err := git.ListBranches(h.repoDir)
	if err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}
	writeJSON(w, branches)
}

func (h *handler) handleStatus(w http.ResponseWriter, r *http.Request) {
	status, err := git.GetRepoStatus(h.repoDir)
	if err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}
	writeJSON(w, status)
}

func writeJSON(w http.ResponseWriter, data any) {
	w.Header().Set("Content-Type", "application/json")
	if err := json.NewEncoder(w).Encode(data); err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
	}
}

func writeError(w http.ResponseWriter, code int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(map[string]string{"error": msg})
}
