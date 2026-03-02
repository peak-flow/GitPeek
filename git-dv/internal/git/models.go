package git

// DiffLine represents a single line in a unified diff.
type DiffLine struct {
	Type    string `json:"type"`              // "context", "added", "removed", "header"
	Content string `json:"content"`
	OldNo   *int   `json:"oldNo,omitempty"`
	NewNo   *int   `json:"newNo,omitempty"`
}

// Hunk represents a section of changes in a file.
type Hunk struct {
	Header   string     `json:"header"`
	OldStart int        `json:"-"`
	OldCount int        `json:"-"`
	NewStart int        `json:"-"`
	NewCount int        `json:"-"`
	Lines    []DiffLine `json:"lines"`
}

// FileDiff represents the diff for a single file.
type FileDiff struct {
	Path      string `json:"path"`
	OldPath   string `json:"oldPath,omitempty"`
	Status    string `json:"status"` // "added", "modified", "deleted", "renamed"
	Additions int    `json:"additions"`
	Deletions int    `json:"deletions"`
	IsBinary  bool   `json:"isBinary,omitempty"`
	Hunks     []Hunk `json:"hunks"`
}

// DiffResult is the complete diff response.
type DiffResult struct {
	Base           string     `json:"base"`
	Head           string     `json:"head"`
	Mode           string     `json:"mode"`
	Files          []FileDiff `json:"files"`
	TotalAdditions int        `json:"totalAdditions"`
	TotalDeletions int        `json:"totalDeletions"`
}

// BranchInfo represents a git branch.
type BranchInfo struct {
	Name    string `json:"name"`
	Current bool   `json:"current"`
}

// RepoStatus represents the current repository state.
type RepoStatus struct {
	RepoName      string `json:"repoName"`
	CurrentBranch string `json:"currentBranch"`
	IsDirty       bool   `json:"isDirty"`
}
