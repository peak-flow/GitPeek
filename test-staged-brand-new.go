package testpkg

// Greeter returns a greeting message
func Greeter(name string) string {
	if name == "" {
		return "Hello, stranger!"
	}
	return "Hello, " + name + "!"
}
