package git_test

import (
	"testing"

	"gitpeek/internal/git"
)

func TestGetCurrentBranch(t *testing.T) {
	branch, err := git.GetCurrentBranch("../..")
	if err != nil {
		t.Fatalf("GetCurrentBranch failed: %v", err)
	}
	if branch == "" {
		t.Fatal("GetCurrentBranch returned empty string")
	}
}

func TestListBranches(t *testing.T) {
	branches, err := git.ListBranches("../..")
	if err != nil {
		t.Fatalf("ListBranches failed: %v", err)
	}
	if len(branches) == 0 {
		t.Fatal("ListBranches returned no branches")
	}
	hasCurrent := false
	for _, b := range branches {
		if b.Current {
			hasCurrent = true
			break
		}
	}
	if !hasCurrent {
		t.Fatal("No branch marked as current")
	}
}

func TestGetDefaultBranch(t *testing.T) {
	branch, err := git.GetDefaultBranch("../..")
	if err != nil {
		t.Fatalf("GetDefaultBranch failed: %v", err)
	}
	if branch != "main" && branch != "master" {
		t.Fatalf("Expected main or master, got %q", branch)
	}
}

func TestGetRepoStatus(t *testing.T) {
	status, err := git.GetRepoStatus("../..")
	if err != nil {
		t.Fatalf("GetRepoStatus failed: %v", err)
	}
	if status.RepoName == "" {
		t.Fatal("RepoName is empty")
	}
	if status.CurrentBranch == "" {
		t.Fatal("CurrentBranch is empty")
	}
}
