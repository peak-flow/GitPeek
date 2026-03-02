package git

import (
	"fmt"
	"os/exec"
	"path/filepath"
	"strings"
)

// runGit executes a git command in the given directory and returns trimmed stdout.
func runGit(dir string, args ...string) (string, error) {
	cmd := exec.Command("git", args...)
	cmd.Dir = dir
	out, err := cmd.Output()
	if err != nil {
		if exitErr, ok := err.(*exec.ExitError); ok {
			return "", fmt.Errorf("git %s: %s", strings.Join(args, " "), string(exitErr.Stderr))
		}
		return "", fmt.Errorf("git %s: %w", strings.Join(args, " "), err)
	}
	return strings.TrimSpace(string(out)), nil
}

// GetCurrentBranch returns the name of the currently checked-out branch.
func GetCurrentBranch(dir string) (string, error) {
	return runGit(dir, "rev-parse", "--abbrev-ref", "HEAD")
}

// GetDefaultBranch returns "main" or "master", whichever exists in the repo.
func GetDefaultBranch(dir string) (string, error) {
	if _, err := runGit(dir, "rev-parse", "--verify", "main"); err == nil {
		return "main", nil
	}
	if _, err := runGit(dir, "rev-parse", "--verify", "master"); err == nil {
		return "master", nil
	}
	return "", fmt.Errorf("neither main nor master branch found")
}

// ListBranches returns all local branches, marking the current one.
func ListBranches(dir string) ([]BranchInfo, error) {
	out, err := runGit(dir, "branch", "--list", "--no-color")
	if err != nil {
		return nil, err
	}
	var branches []BranchInfo
	for _, line := range strings.Split(out, "\n") {
		line = strings.TrimSpace(line)
		if line == "" {
			continue
		}
		current := strings.HasPrefix(line, "* ")
		name := strings.TrimPrefix(line, "* ")
		name = strings.TrimSpace(name)
		branches = append(branches, BranchInfo{Name: name, Current: current})
	}
	return branches, nil
}

// GetRepoStatus returns high-level repository state: name, branch, and dirty flag.
func GetRepoStatus(dir string) (*RepoStatus, error) {
	branch, err := GetCurrentBranch(dir)
	if err != nil {
		return nil, err
	}
	topLevel, err := runGit(dir, "rev-parse", "--show-toplevel")
	if err != nil {
		return nil, err
	}
	repoName := filepath.Base(topLevel)
	statusOut, err := runGit(dir, "status", "--porcelain")
	if err != nil {
		return nil, err
	}
	isDirty := statusOut != ""
	return &RepoStatus{
		RepoName:      repoName,
		CurrentBranch: branch,
		IsDirty:       isDirty,
	}, nil
}
